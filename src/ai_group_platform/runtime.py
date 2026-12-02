"""Provider-neutral composition root for the local Core Platform reference runtime."""
from dataclasses import dataclass
import sqlite3
import math
from typing import Callable, Mapping
from .backup import SQLiteBackupManager
from .contracts import EventContractRegistry
from .events import EventEnvelope, SQLiteEventOutbox
from .health import HealthRegistry, MetricRegistry
from .inbox import SQLiteConsumerInbox
from .unit_of_work import SQLiteRepositoryUnitOfWorkFactory
from .probes import SQLiteOutboxHealthProbe
from .scheduler_probe import SQLiteSchedulerHealthProbe
from .publisher import ContractAwarePublisher
from .scheduler import SQLiteRecurringScheduler
from .worker import EventHandler, EventWorker, SQLiteWorkerHeartbeatStore
from .worker_probe import WorkerHeartbeatHealthProbe
from .usage import SQLiteProviderUsageGuard
from .model_registry import SQLiteModelConfigurationStore
from .model_catalog import SQLiteModelCandidateCatalog
from .model_evaluation_store import SQLiteModelEvaluationReportStore
from .model_research_sources import SQLiteModelResearchSourceRegistry
from .incidents import HealthIncidentBridge, SQLiteIncidentRegistry

@dataclass(frozen=True,slots=True)
class RuntimeOptions:
    max_attempts: int=5
    base_backoff_seconds: int=2
    lease_seconds: int=60
    outbox_warning_pending: int=100
    outbox_critical_pending: int=1000
    scheduler_warning_overdue: int=1
    scheduler_critical_overdue: int=25
    metrics_enabled: bool=True

    def __post_init__(self):
        if self.max_attempts<1 or self.base_backoff_seconds<0 or self.lease_seconds<1:
            raise ValueError("invalid event delivery options")
        if self.outbox_warning_pending<0 or self.outbox_critical_pending<=self.outbox_warning_pending:
            raise ValueError("invalid outbox health thresholds")
        if self.scheduler_warning_overdue<0 or self.scheduler_critical_overdue<=self.scheduler_warning_overdue:
            raise ValueError("invalid scheduler health thresholds")

class PlatformRuntime:
    """Wires one SQLite connection into the local platform service components.

    The caller owns the connection lifecycle. This class does not start threads,
    open network listeners, load credentials, or select external providers.
    """

    def __init__(self,connection: sqlite3.Connection,*,consumer_name: str,
                 contracts: EventContractRegistry,handlers: Mapping[str,EventHandler],
                 options: RuntimeOptions|None=None,
                 usage_approval_verifier: Callable | None = None,
                 consumer_repositories: Mapping[str, object] | None = None):
        if connection is None or contracts is None:
            raise ValueError("database connection and contract registry are required")
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("a shared sqlite3.Connection is required")
        if connection.in_transaction:
            raise RuntimeError("PlatformRuntime initialization requires an idle connection")
        if not consumer_name or len(consumer_name)>128:
            raise ValueError("consumer_name is required and must be <=128 characters")
        unknown_handlers={event_type for event_type in handlers if not contracts.supports_event_type(event_type)}
        if unknown_handlers:
            raise ValueError("every handler must have at least one registered event contract")
        self.connection=connection
        self.options=options or RuntimeOptions()
        self.metrics=MetricRegistry() if self.options.metrics_enabled else None
        self.health=HealthRegistry()
        self.contracts=contracts
        self.outbox=SQLiteEventOutbox(
            connection,max_attempts=self.options.max_attempts,
            base_backoff_seconds=self.options.base_backoff_seconds,
            lease_seconds=self.options.lease_seconds
        )
        self.model_research_sources=SQLiteModelResearchSourceRegistry(connection)
        repositories = dict(consumer_repositories or {})
        if "model_research_sources" in repositories:
            raise ValueError("model_research_sources is a reserved consumer repository name")
        repositories["model_research_sources"] = self.model_research_sources
        self.consumer_unit_of_work_factory=SQLiteRepositoryUnitOfWorkFactory(
            connection,repositories=repositories
        )
        self.inbox=SQLiteConsumerInbox(
            connection,unit_of_work_factory=self.consumer_unit_of_work_factory
        )
        self.publisher=ContractAwarePublisher(contracts,self.outbox)
        self.worker_heartbeat=SQLiteWorkerHeartbeatStore(connection,consumer_name)
        self.worker=EventWorker(consumer_name,self.outbox,self.inbox,handlers,metrics=self.metrics,heartbeat=self.worker_heartbeat)
        self.worker_health=WorkerHeartbeatHealthProbe(self.worker_heartbeat,self.health,metrics=self.metrics)
        self.scheduler=SQLiteRecurringScheduler(self.publisher)
        self.outbox_health=SQLiteOutboxHealthProbe(
            self.outbox,self.health,
            warning_pending=self.options.outbox_warning_pending,
            critical_pending=self.options.outbox_critical_pending,
            metrics=self.metrics
        )
        self.scheduler_health=SQLiteSchedulerHealthProbe(
            self.scheduler,self.health,
            warning_overdue=self.options.scheduler_warning_overdue,
            critical_overdue=self.options.scheduler_critical_overdue,
            metrics=self.metrics
        )
        self.backups=SQLiteBackupManager()
        self.incidents=SQLiteIncidentRegistry(connection)
        self.health_incidents=HealthIncidentBridge(self.incidents)
        self.model_configurations=SQLiteModelConfigurationStore(connection)
        self.model_catalog=SQLiteModelCandidateCatalog(connection)
        self.model_evaluation_reports=SQLiteModelEvaluationReportStore(connection)
        self._model_research_handler=None
        self.usage_guard=SQLiteProviderUsageGuard(
            connection, approval_verifier=usage_approval_verifier,
        )

    @classmethod
    def with_foundation(
        cls, connection: sqlite3.Connection, *, consumer_name: str,
        contracts: EventContractRegistry, handlers: Mapping[str, EventHandler],
        foundation_application, options: RuntimeOptions | None = None,
    ):
        """Compose the runtime with a Foundation app on the exact same durable DB."""
        repository = getattr(foundation_application, "repository", None)
        if repository is None or getattr(repository, "connection", None) is not connection:
            raise ValueError(
                "FoundationApplication must use the exact same SQLite connection as PlatformRuntime"
            )
        access = getattr(foundation_application, "access", None)
        owner_id = getattr(access, "owner_id", None)
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("FoundationApplication must expose a configured Owner principal")
        from group_foundation.usage_approval import FoundationProviderUsageApprovalVerifier
        verifier = FoundationProviderUsageApprovalVerifier(repository, owner_id=owner_id)
        return cls(
            connection, consumer_name=consumer_name, contracts=contracts,
            handlers=handlers, options=options,
            usage_approval_verifier=verifier,
        )

    def configure_model_research(self, checker):
        """Register the injected official-source checker on this runtime's worker."""
        from .model_research_schedule import (
            MODEL_RESEARCH_SOURCE_CHECK_EVENT,
            ModelResearchSourceCheckHandler,
            register_model_research_event_contract,
        )
        if self._model_research_handler is not None:
            raise ValueError("model research checker is already configured")
        register_model_research_event_contract(self.contracts)
        handler=ModelResearchSourceCheckHandler(checker)
        handlers=dict(self.worker.handlers)
        handlers[MODEL_RESEARCH_SOURCE_CHECK_EVENT]=handler
        self.worker=EventWorker(
            self.worker.consumer_name,self.outbox,self.inbox,handlers,metrics=self.metrics,
            heartbeat=self.worker_heartbeat
        )
        self._model_research_handler=handler
        return handler

    def configure_official_model_research(self,*,actor_id,business_id,first_run_at,fetcher=None):
        """Seed reviewed public sources and schedule them without starting network work."""
        from .official_model_sources import (
            OFFICIAL_MODEL_RESEARCH_ALLOWED_HOSTS,
            seed_official_model_research_sources,
        )
        from .model_research_fetcher import OfficialModelSourceFetcher
        checker=fetcher or OfficialModelSourceFetcher(
            allowed_hosts=OFFICIAL_MODEL_RESEARCH_ALLOWED_HOSTS
        )
        sources=seed_official_model_research_sources(
            self.model_research_sources,actor_id=actor_id
        )
        self.configure_model_research(checker)
        schedules=tuple(
            self.schedule_model_research_source(
                source,business_id=business_id,next_run_at=first_run_at,
                correlation_id=f"model-research-source:{source.source.source_id}",
            )
            for source in sources if source.source.enabled
        )
        return sources,schedules

    def schedule_model_research_source(self,source,*,business_id,next_run_at,correlation_id):
        """Schedule one enabled source using its registry-defined check interval."""
        from .model_research_schedule import create_model_research_source_schedule
        return create_model_research_source_schedule(
            self.scheduler,source,business_id=business_id,
            next_run_at=next_run_at,correlation_id=correlation_id,
        )

    def run_model_research_cycle(self,*,now=None,schedule_limit=100,worker_limit=100):
        """Run one bounded scheduler/worker cycle; a supervisor owns repetition."""
        if self._model_research_handler is None:
            raise RuntimeError("model research checker must be configured before running a cycle")
        schedule_result=self.run_scheduler_once(now=now,limit=schedule_limit)
        worker_result=self.run_worker_once(now=now,limit=worker_limit)
        return schedule_result,worker_result

    def publish(self,envelope: EventEnvelope,*,idempotency_key: str,available_at=None,commit=True):
        return self.publisher.publish(envelope,idempotency_key=idempotency_key,available_at=available_at,commit=commit)

    def run_worker_once(self,*,limit=1,now=None):
        return self.worker.run_once(limit=limit,now=now)

    def run_scheduler_once(self,*,now=None,limit=100,max_catch_up_per_schedule=10):
        return self.scheduler.tick(now=now,limit=limit,max_catch_up_per_schedule=max_catch_up_per_schedule)

    def check_health(self):
        return self.outbox_health.check()

    def check_worker_health(self,*,now=None,max_age_seconds=120.0):
        if isinstance(max_age_seconds,bool) or not isinstance(max_age_seconds,(int,float)) or not math.isfinite(max_age_seconds) or max_age_seconds<=0:
            raise ValueError("max_age_seconds must be a positive finite number")
        self.worker_health.max_age_seconds=float(max_age_seconds)
        return self.worker_health.check(now=now)

    def check_scheduler_health(self,*,now=None):
        return self.scheduler_health.check(now=now)

    def record_health_incidents(self, business_id: str, *, max_age_seconds=None):
        """Persist Business-scoped incidents from the latest aggregate health probes."""
        snapshot = self.check_all_health(max_age_seconds=max_age_seconds)
        return self.health_incidents.record_snapshot(business_id, snapshot)

    def check_all_health(self,*,max_age_seconds=None,now=None):
        """Run outbox, scheduler and durable worker probes in one readiness snapshot."""
        self.outbox_health.check(now=now)
        self.scheduler_health.check(now=now)
        if max_age_seconds is not None:
            if isinstance(max_age_seconds,bool) or not isinstance(max_age_seconds,(int,float)) or not math.isfinite(max_age_seconds) or max_age_seconds<=0:
                raise ValueError("max_age_seconds must be a positive finite number")
            self.worker_health.max_age_seconds=float(max_age_seconds)
        self.worker_health.check(now=now)
        return self.health.snapshot(max_age_seconds=max_age_seconds,now=now)

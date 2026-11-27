"""Versioned event payload contracts with fail-closed validation."""
from dataclasses import dataclass
from enum import StrEnum
import json
from types import MappingProxyType
from typing import Mapping

class ContractError(ValueError):
    pass

class JsonKind(StrEnum):
    STRING="string"; INTEGER="integer"; NUMBER="number"; BOOLEAN="boolean"; OBJECT="object"; ARRAY="array"; NULL="null"

_KIND_TYPES={JsonKind.STRING:(str,),JsonKind.INTEGER:(int,),JsonKind.NUMBER:(int,float),JsonKind.BOOLEAN:(bool,),JsonKind.OBJECT:(dict,),JsonKind.ARRAY:(list,),JsonKind.NULL:(type(None),)}

@dataclass(frozen=True,slots=True)
class EventContract:
    event_type: str
    schema_version: int
    required_fields: Mapping[str,JsonKind]
    optional_fields: Mapping[str,JsonKind]=None
    max_payload_bytes: int=65536
    def __post_init__(self):
        if not self.event_type or len(self.event_type)>128: raise ContractError("invalid event type")
        if self.schema_version<1: raise ContractError("schema version must be positive")
        if self.max_payload_bytes<1 or self.max_payload_bytes>1048576: raise ContractError("payload limit must be between 1 byte and 1 MiB")
        optional=self.optional_fields or {}
        if set(self.required_fields)&set(optional): raise ContractError("field cannot be both required and optional")
        for name,kind in {**self.required_fields,**optional}.items():
            if not isinstance(name,str) or not name or len(name)>128: raise ContractError("invalid payload field name")
            if not isinstance(kind,JsonKind): raise ContractError("field types must use JsonKind")
        object.__setattr__(self,"required_fields",MappingProxyType(dict(self.required_fields)))
        object.__setattr__(self,"optional_fields",MappingProxyType(dict(optional)))

class EventContractRegistry:
    """Exact-version contracts; unknown event types and versions are rejected."""
    def __init__(self): self._contracts={}
    def register(self,contract: EventContract):
        key=(contract.event_type,contract.schema_version)
        if key in self._contracts: raise ContractError("event contract version already registered")
        versions=[version for event_type,version in self._contracts if event_type==contract.event_type]
        if versions and contract.schema_version<=max(versions): raise ContractError("new contract versions must increase monotonically")
        self._contracts[key]=contract
        return contract
    @staticmethod
    def _matches(value,kind):
        if kind==JsonKind.INTEGER: return isinstance(value,int) and not isinstance(value,bool)
        if kind==JsonKind.NUMBER: return isinstance(value,(int,float)) and not isinstance(value,bool)
        return isinstance(value,_KIND_TYPES[kind])
    def supports_event_type(self,event_type: str) -> bool:
        return any(registered_type==event_type for registered_type,_ in self._contracts)

    def validate(self,envelope):
        contract=self._contracts.get((envelope.event_type,envelope.schema_version))
        if contract is None: raise ContractError("event type or schema version is not registered")
        payload=dict(envelope.payload)
        allowed=set(contract.required_fields)|set(contract.optional_fields)
        if set(payload)-allowed: raise ContractError("payload contains fields outside the registered contract")
        if set(contract.required_fields)-set(payload): raise ContractError("payload is missing required contract fields")
        for name,value in payload.items():
            kind=contract.required_fields.get(name,contract.optional_fields.get(name))
            if not self._matches(value,kind): raise ContractError(f"payload field has invalid type: {name}")
        try: encoded=json.dumps(payload,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
        except (TypeError,ValueError) as exc: raise ContractError("payload is not finite JSON data") from exc
        if len(encoded)>contract.max_payload_bytes: raise ContractError("payload exceeds registered size limit")
        return True

"""Governed local country, language and product reference data for TIA research."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import unicodedata
from typing import Protocol

import pycountry
from babel.core import Locale, get_global

from tia.discovery.country_map import CountryLocalizedName, ExplicitCountryConstraint
from tia.discovery.query_planner import DEFAULT_SOURCE_CATEGORIES, LocalizedQueryTerms
from tia.discovery.research_desk import TIAResearchDeskInputIssue
from tia.discovery.research_desk_inputs import (
    TIAResearchDeskReferenceData, TIAResearchDeskReferenceDataProvider,
)
from tia.products.models import (
    ProductServiceAlias, ProductServiceAliasMatchState,
    ProductServiceClassification, ProductServiceClassificationState,
    ProductServiceIdentity, ProductServiceKind, ProductServiceLifecycleState,
)
from tia.requests.models import TradeRequest


@dataclass(frozen=True, slots=True)
class CountryReference:
    country_code: str
    country_name: str
    alpha3: str


class CountryReferenceRegistry(Protocol):
    def resolve_country(self, value: str) -> CountryReference | None:
        ...

    def languages_for_country(self, country_code: str) -> tuple[str, ...]:
        ...

    def localized_country_name(self, country_code: str, language: str) -> str | None:
        ...


def _country_key(value: str) -> str:
    folded = unicodedata.normalize("NFKD", value).casefold()
    normalized = "".join(
        character for character in folded
        if not unicodedata.combining(character)
    )
    return " ".join(
        "".join(character if character.isalnum() else " " for character in normalized).split()
    )


class BabelCountryReferenceRegistry:
    """ISO 3166 lookup from pycountry plus official language/local names from CLDR."""

    _OFFICIAL_STATUSES = frozenset({"official", "de_facto_official", "official_regional"})

    def __init__(self) -> None:
        aliases: dict[str, set[str]] = {}
        self._countries: dict[str, CountryReference] = {}
        for country in pycountry.countries:
            code = getattr(country, "alpha_2", None)
            alpha3 = getattr(country, "alpha_3", None)
            name = getattr(country, "name", None)
            if not code or not alpha3 or not name:
                continue
            reference = CountryReference(code, name, alpha3)
            self._countries[code] = reference
            for field in ("name", "official_name", "common_name", "alpha_2", "alpha_3"):
                alias = getattr(country, field, None)
                if isinstance(alias, str) and alias.strip():
                    aliases.setdefault(_country_key(alias), set()).add(code)
        common_aliases = {
            "usa": "US",
            "united states of america": "US",
            "uk": "GB",
            "uae": "AE",
            "united arab emirates": "AE",
            "south korea": "KR",
            "north korea": "KP",
            "russia": "RU",
        }
        for alias, code in common_aliases.items():
            if code in self._countries:
                aliases.setdefault(_country_key(alias), set()).add(code)
        for ambiguous_alias, codes in {
            "Congo": ("CG", "CD"),
            "Guinea": ("GN", "GQ", "GW"),
        }.items():
            aliases.setdefault(_country_key(ambiguous_alias), set()).update(
                code for code in codes if code in self._countries
            )
        for alias, code in {"Turkey": "TR", "Ivory Coast": "CI"}.items():
            if code in self._countries:
                aliases.setdefault(_country_key(alias), set()).add(code)
        self._aliases = aliases
        self._territory_languages = get_global("territory_languages") or {}

    def resolve_country(self, value: str) -> CountryReference | None:
        if not isinstance(value, str) or not value.strip():
            return None
        matches = self._aliases.get(_country_key(value), set())
        if len(matches) != 1:
            return None
        return self._countries[next(iter(matches))]

    def languages_for_country(self, country_code: str) -> tuple[str, ...]:
        if country_code not in self._countries:
            return ()
        entries = self._territory_languages.get(country_code, {})
        ranked = []
        if isinstance(entries, dict):
            for language, metadata in entries.items():
                if not isinstance(metadata, dict):
                    continue
                if metadata.get("official_status") not in self._OFFICIAL_STATUSES:
                    continue
                if not isinstance(language, str) or not 2 <= len(language) <= 3:
                    continue
                population = metadata.get("population_percent", 0)
                try:
                    population = float(population)
                except (TypeError, ValueError):
                    population = 0.0
                ranked.append((population, language.lower()))
        ranked.sort(key=lambda item: (-item[0], item[1]))
        return tuple(language for _, language in ranked[:3])

    def localized_country_name(self, country_code: str, language: str) -> str | None:
        if country_code not in self._countries:
            return None
        try:
            locale = Locale.parse(language)
        except (TypeError, ValueError):
            return None
        name = locale.territories.get(country_code)
        return name if isinstance(name, str) and name.strip() else None


@dataclass(frozen=True, slots=True)
class LocalizedTradeVocabulary:
    language: str
    supplier_terms: tuple[str, ...]
    source_category_terms: tuple[tuple[str, tuple[str, ...]], ...]


class TradeVocabularyRegistry(Protocol):
    def get(self, language: str) -> LocalizedTradeVocabulary | None:
        ...


class CuratedTradeVocabularyRegistry:
    """Versioned, human-authored trade-search vocabulary; never machine-translates."""

    _VOCABULARY = {
        "en": {
            "supplier": ("producer", "exporter", "manufacturer", "packer", "cooperative"),
            "categories": {
                "official_export_portal": ("official export portal",),
                "business_registry": ("business registry", "company registry"),
                "agriculture_authority": ("agriculture authority", "ministry of agriculture"),
                "chamber_or_association": ("chamber of commerce", "trade association"),
                "producer_packer_exporter": ("producer", "packer", "exporter"),
            },
        },
        "pl": {
            "supplier": ("producent", "eksporter", "producent rolny", "pakowalnia", "spółdzielnia"),
            "categories": {
                "official_export_portal": ("oficjalny portal eksportowy",),
                "business_registry": ("rejestr przedsiębiorców", "rejestr firm"),
                "agriculture_authority": ("ministerstwo rolnictwa", "urząd rolnictwa"),
                "chamber_or_association": ("izba gospodarcza", "stowarzyszenie branżowe"),
                "producer_packer_exporter": ("producent", "pakowalnia", "eksporter"),
            },
        },
        "ar": {
            "supplier": ("منتج", "مُصدّر", "مصنّع", "محطة تعبئة", "تعاونية"),
            "categories": {
                "official_export_portal": ("بوابة التصدير الرسمية",),
                "business_registry": ("السجل التجاري", "سجل الشركات"),
                "agriculture_authority": ("وزارة الزراعة", "هيئة الزراعة"),
                "chamber_or_association": ("غرفة التجارة", "جمعية تجارية"),
                "producer_packer_exporter": ("منتج", "محطة تعبئة", "مُصدّر"),
            },
        },
        "fr": {
            "supplier": ("producteur", "exportateur", "fabricant", "conditionneur", "coopérative"),
            "categories": {
                "official_export_portal": ("portail officiel d’exportation",),
                "business_registry": ("registre du commerce", "registre des entreprises"),
                "agriculture_authority": ("ministère de l’agriculture", "autorité agricole"),
                "chamber_or_association": ("chambre de commerce", "association professionnelle"),
                "producer_packer_exporter": ("producteur", "conditionneur", "exportateur"),
            },
        },
        "es": {
            "supplier": ("productor", "exportador", "fabricante", "empacador", "cooperativa"),
            "categories": {
                "official_export_portal": ("portal oficial de exportación",),
                "business_registry": ("registro mercantil", "registro de empresas"),
                "agriculture_authority": ("ministerio de agricultura", "autoridad agrícola"),
                "chamber_or_association": ("cámara de comercio", "asociación comercial"),
                "producer_packer_exporter": ("productor", "empacador", "exportador"),
            },
        },
        "de": {
            "supplier": ("hersteller", "produzent", "exporteur", "verpacker", "genossenschaft"),
            "categories": {
                "official_export_portal": ("offizielles exportportal",),
                "business_registry": ("handelsregister", "unternehmensregister"),
                "agriculture_authority": ("landwirtschaftsministerium", "landwirtschaftsbehörde"),
                "chamber_or_association": ("handelskammer", "branchenverband"),
                "producer_packer_exporter": ("produzent", "verpacker", "exporteur"),
            },
        },
        "it": {
            "supplier": ("produttore", "esportatore", "fabbricante", "confezionatore", "cooperativa"),
            "categories": {
                "official_export_portal": ("portale ufficiale per l’esportazione",),
                "business_registry": ("registro delle imprese",),
                "agriculture_authority": ("ministero dell’agricoltura", "autorità agricola"),
                "chamber_or_association": ("camera di commercio", "associazione di categoria"),
                "producer_packer_exporter": ("produttore", "confezionatore", "esportatore"),
            },
        },
        "tr": {
            "supplier": ("üretici", "ihracatçı", "imalatçı", "paketleyici", "kooperatif"),
            "categories": {
                "official_export_portal": ("resmî ihracat portalı",),
                "business_registry": ("ticaret sicili", "şirket sicili"),
                "agriculture_authority": ("tarım bakanlığı", "tarım kurumu"),
                "chamber_or_association": ("ticaret odası", "sektör derneği"),
                "producer_packer_exporter": ("üretici", "paketleyici", "ihracatçı"),
            },
        },
        "pt": {
            "supplier": ("produtor", "exportador", "fabricante", "embalador", "cooperativa"),
            "categories": {
                "official_export_portal": ("portal oficial de exportação",),
                "business_registry": ("registro comercial", "registro de empresas"),
                "agriculture_authority": ("ministério da agricultura", "autoridade agrícola"),
                "chamber_or_association": ("câmara de comércio", "associação comercial"),
                "producer_packer_exporter": ("produtor", "embalador", "exportador"),
            },
        },
        "ru": {
            "supplier": ("производитель", "экспортер", "изготовитель", "упаковщик", "кооператив"),
            "categories": {
                "official_export_portal": ("официальный экспортный портал",),
                "business_registry": ("реестр предприятий", "торговый реестр"),
                "agriculture_authority": ("министерство сельского хозяйства",),
                "chamber_or_association": ("торговая палата", "отраслевая ассоциация"),
                "producer_packer_exporter": ("производитель", "упаковщик", "экспортер"),
            },
        },
        "zh": {
            "supplier": ("生产商", "出口商", "制造商", "包装商", "合作社"),
            "categories": {
                "official_export_portal": ("官方出口门户",),
                "business_registry": ("企业登记处", "商业登记"),
                "agriculture_authority": ("农业部门", "农业部"),
                "chamber_or_association": ("商会", "行业协会"),
                "producer_packer_exporter": ("生产商", "包装商", "出口商"),
            },
        },
        "ja": {
            "supplier": ("生産者", "輸出業者", "製造業者", "包装業者", "協同組合"),
            "categories": {
                "official_export_portal": ("公式輸出ポータル",),
                "business_registry": ("商業登記簿", "企業登記"),
                "agriculture_authority": ("農業省", "農業当局"),
                "chamber_or_association": ("商工会議所", "業界団体"),
                "producer_packer_exporter": ("生産者", "包装業者", "輸出業者"),
            },
        },
        "ko": {
            "supplier": ("생산자", "수출업체", "제조업체", "포장업체", "협동조합"),
            "categories": {
                "official_export_portal": ("공식 수출 포털",),
                "business_registry": ("사업자등록", "기업 등록"),
                "agriculture_authority": ("농림축산식품부", "농업 당국"),
                "chamber_or_association": ("상공회의소", "무역협회"),
                "producer_packer_exporter": ("생산자", "포장업체", "수출업체"),
            },
        },
        "nl": {
            "supplier": ("producent", "exporteur", "fabrikant", "verpakker", "coöperatie"),
            "categories": {
                "official_export_portal": ("officieel exportportaal",),
                "business_registry": ("handelsregister", "bedrijvenregister"),
                "agriculture_authority": ("ministerie van landbouw", "landbouwautoriteit"),
                "chamber_or_association": ("kamer van koophandel", "branchevereniging"),
                "producer_packer_exporter": ("producent", "verpakker", "exporteur"),
            },
        },
        "hi": {
            "supplier": ("उत्पादक", "निर्यातक", "निर्माता", "पैकर", "सहकारी संस्था"),
            "categories": {
                "official_export_portal": ("आधिकारिक निर्यात पोर्टल",),
                "business_registry": ("कंपनी रजिस्टर", "व्यवसाय पंजीकरण"),
                "agriculture_authority": ("कृषि मंत्रालय", "कृषि प्राधिकरण"),
                "chamber_or_association": ("वाणिज्य मंडल", "व्यापार संघ"),
                "producer_packer_exporter": ("उत्पादक", "पैकर", "निर्यातक"),
            },
        },
        "id": {
            "supplier": ("produsen", "eksportir", "pabrikan", "pengemas", "koperasi"),
            "categories": {
                "official_export_portal": ("portal ekspor resmi",),
                "business_registry": ("daftar perusahaan", "registrasi usaha"),
                "agriculture_authority": ("kementerian pertanian", "otoritas pertanian"),
                "chamber_or_association": ("kamar dagang", "asosiasi perdagangan"),
                "producer_packer_exporter": ("produsen", "pengemas", "eksportir"),
            },
        },
        "vi": {
            "supplier": ("nhà sản xuất", "nhà xuất khẩu", "nhà chế biến", "cơ sở đóng gói", "hợp tác xã"),
            "categories": {
                "official_export_portal": ("cổng xuất khẩu chính thức",),
                "business_registry": ("đăng ký doanh nghiệp", "sổ đăng ký kinh doanh"),
                "agriculture_authority": ("bộ nông nghiệp", "cơ quan nông nghiệp"),
                "chamber_or_association": ("phòng thương mại", "hiệp hội ngành hàng"),
                "producer_packer_exporter": ("nhà sản xuất", "cơ sở đóng gói", "nhà xuất khẩu"),
            },
        },
        "th": {
            "supplier": ("ผู้ผลิต", "ผู้ส่งออก", "ผู้ผลิตสินค้า", "ผู้บรรจุ", "สหกรณ์"),
            "categories": {
                "official_export_portal": ("พอร์ทัลส่งออกอย่างเป็นทางการ",),
                "business_registry": ("ทะเบียนธุรกิจ", "ทะเบียนบริษัท"),
                "agriculture_authority": ("กระทรวงเกษตร", "หน่วยงานเกษตร"),
                "chamber_or_association": ("หอการค้า", "สมาคมการค้า"),
                "producer_packer_exporter": ("ผู้ผลิต", "ผู้บรรจุ", "ผู้ส่งออก"),
            },
        },
        "uk": {
            "supplier": ("виробник", "експортер", "пакувальник", "переробник", "кооператив"),
            "categories": {
                "official_export_portal": ("офіційний експортний портал",),
                "business_registry": ("реєстр підприємств", "державний реєстр"),
                "agriculture_authority": ("міністерство аграрної політики", "аграрний орган"),
                "chamber_or_association": ("торгово-промислова палата", "галузева асоціація"),
                "producer_packer_exporter": ("виробник", "пакувальник", "експортер"),
            },
        },
    }

    def get(self, language: str) -> LocalizedTradeVocabulary | None:
        record = self._VOCABULARY.get(language.lower())
        if record is None:
            return None
        return LocalizedTradeVocabulary(
            language=language.lower(),
            supplier_terms=record["supplier"],
            source_category_terms=tuple(
                (category, record["categories"][category])
                for category in DEFAULT_SOURCE_CATEGORIES
                if category in record["categories"]
            ),
        )


@dataclass(frozen=True, slots=True)
class ProductReferenceBundle:
    identity: ProductServiceIdentity | None = None
    aliases: tuple[ProductServiceAlias, ...] = ()
    classifications: tuple[ProductServiceClassification, ...] = ()

    def __post_init__(self) -> None:
        if self.identity is not None and not isinstance(self.identity, ProductServiceIdentity):
            raise TypeError("identity must be a ProductServiceIdentity")
        if not isinstance(self.aliases, tuple) or any(
            not isinstance(item, ProductServiceAlias) for item in self.aliases
        ):
            raise TypeError("aliases must be a tuple of ProductServiceAlias records")
        if not isinstance(self.classifications, tuple) or any(
            not isinstance(item, ProductServiceClassification) for item in self.classifications
        ):
            raise TypeError("classifications must be a tuple of ProductServiceClassification records")


class TIAProductReferenceProvider(Protocol):
    def resolve(self, request: TradeRequest, *, now: str) -> ProductReferenceBundle:
        ...


class RequestScopedProductReferenceProvider:
    """Honest fallback while AD-023 product identity persistence remains unresolved."""

    def resolve(self, request: TradeRequest, *, now: str) -> ProductReferenceBundle:
        return ProductReferenceBundle()


class BabelTIAResearchDeskReferenceDataProvider(TIAResearchDeskReferenceDataProvider):
    """Build adaptive country/language/product inputs without network or guessed roles."""

    def __init__(
        self,
        *,
        country_registry: CountryReferenceRegistry | None = None,
        vocabulary: TradeVocabularyRegistry | None = None,
        product_references: TIAProductReferenceProvider | None = None,
    ) -> None:
        self._countries = country_registry or BabelCountryReferenceRegistry()
        self._vocabulary = vocabulary or CuratedTradeVocabularyRegistry()
        self._products = product_references or RequestScopedProductReferenceProvider()

    @staticmethod
    def _product_fingerprint(request: TradeRequest) -> str:
        product = request.product
        payload = {
            "scope": {
                "group_id": request.scope.group_id,
                "company_id": request.scope.company_id,
                "business_id": request.scope.business_id,
            },
            "product_name": product.product_name,
            "grade_or_intended_use": product.grade_or_intended_use,
            "epa_dha_min_pct": None if product.epa_dha_min_pct is None else str(product.epa_dha_min_pct),
            "ffa_max_pct": None if product.ffa_max_pct is None else str(product.ffa_max_pct),
            "volatile_moisture_max_pct": None if product.volatile_moisture_max_pct is None else str(product.volatile_moisture_max_pct),
            "insoluble_impurities_max_pct": None if product.insoluble_impurities_max_pct is None else str(product.insoluble_impurities_max_pct),
            "other_requirements": list(product.other_requirements),
        }
        digest = hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return f"request-product:v1:{digest}"

    @staticmethod
    def _unique(values: tuple[str, ...], *, limit: int = 8) -> tuple[str, ...]:
        return tuple(dict.fromkeys(value.strip() for value in values if isinstance(value, str) and value.strip()))[:limit]

    def load(self, request: TradeRequest, *, now: str) -> TIAResearchDeskReferenceData:
        if not isinstance(request, TradeRequest):
            raise TypeError("reference data requires an exact TIA TradeRequest")
        product_bundle = self._products.resolve(request, now=now)
        if not isinstance(product_bundle, ProductReferenceBundle):
            raise TypeError("product reference provider must return ProductReferenceBundle")
        issues: list[TIAResearchDeskInputIssue] = []

        identity = product_bundle.identity
        if identity is not None and (
            identity.scope != request.scope
            or identity.lifecycle_state != ProductServiceLifecycleState.ACTIVE
            or identity.kind not in {ProductServiceKind.PRODUCT, ProductServiceKind.COMMODITY}
        ):
            issues.append(TIAResearchDeskInputIssue(
                code="PRODUCT_IDENTITY_NOT_EXACT_ACTIVE",
                detail="The resolved product identity is not active or does not match the exact Business scope; a request-scoped fingerprint is used.",
            ))
            identity = None
        if identity is None:
            product_key = self._product_fingerprint(request)
            issues.append(TIAResearchDeskInputIssue(
                code="PRODUCT_IDENTITY_REQUEST_SCOPED",
                detail="No persisted canonical ProductServiceIdentity is available; this plan uses an exact request-specification fingerprint only.",
            ))
        else:
            product_key = f"{identity.product_service_id}@v{identity.version}"

        aliases_by_language: dict[str, list[str]] = {}
        if identity is not None:
            for alias in product_bundle.aliases:
                if (
                    alias.product_service_id != identity.product_service_id
                    or alias.scope != request.scope
                    or alias.match_state != ProductServiceAliasMatchState.CONFIRMED
                    or not alias.language
                ):
                    continue
                aliases_by_language.setdefault(alias.language.lower().split("-")[0], []).append(alias.observed_text)

        commodity_categories = ()
        if identity is not None:
            accepted = tuple(
                item for item in product_bundle.classifications
                if (
                    item.product_service_id == identity.product_service_id
                    and item.scope == request.scope
                    and item.state == ProductServiceClassificationState.ACCEPTED
                )
            )
            commodity_categories = self._unique(tuple(
                f"{item.taxonomy_id}@{item.taxonomy_version}:{item.code}"
                for item in accepted
            ), limit=12)
        if not commodity_categories:
            commodity_categories = ("unclassified_product",)
            issues.append(TIAResearchDeskInputIssue(
                code="PRODUCT_TAXONOMY_UNCLASSIFIED",
                detail="No exact accepted product taxonomy classification is available; discovery remains broad and unclassified.",
            ))

        explicit_constraints: list[ExplicitCountryConstraint] = []
        country_by_code: dict[str, CountryReference] = {}
        constraint_sources = (
            ("origin_countries", "origin"),
            ("supplier_countries", "supplier_market"),
            ("buyer_country", "buyer_market"),
            ("destination_country", "destination"),
            ("transit_countries", "transit"),
        )
        seen_constraints: set[tuple[str, str]] = set()
        for field_name, role in constraint_sources:
            raw_values = getattr(request, field_name)
            if isinstance(raw_values, str):
                raw_values = (raw_values,)
            for raw_country in raw_values or ():
                country = self._countries.resolve_country(raw_country)
                if country is None:
                    issues.append(TIAResearchDeskInputIssue(
                        code="COUNTRY_REFERENCE_UNRESOLVED",
                        detail=f"The explicit TradeRequest field {field_name} contains a country name/code that is unknown or ambiguous; no country role was guessed.",
                    ))
                    continue
                key = (country.country_code, role)
                if key in seen_constraints:
                    continue
                seen_constraints.add(key)
                country_by_code[country.country_code] = country
                explicit_constraints.append(ExplicitCountryConstraint(
                    country_code=country.country_code,
                    country_name=country.country_name,
                    role=role,
                    rationale=f"Explicit user-provided TradeRequest.{field_name} constraint.",
                ))
        if request.target_countries:
            issues.append(TIAResearchDeskInputIssue(
                code="AMBIGUOUS_TARGET_COUNTRIES_NOT_ROLE_ASSIGNED",
                detail="TradeRequest.target_countries is not interpreted as origin, supplier market or destination without an explicit role.",
            ))

        local_languages: set[str] = set()
        for country in country_by_code.values():
            languages = self._countries.languages_for_country(country.country_code)
            if not languages:
                issues.append(TIAResearchDeskInputIssue(
                    code="COUNTRY_LANGUAGE_METADATA_MISSING",
                    detail=f"No official-language metadata is available for ISO country {country.country_code}; English discovery remains available.",
                ))
            local_languages.update(language for language in languages if language != "en")

        localized_country_names: list[CountryLocalizedName] = []
        for country in country_by_code.values():
            country_languages = self._countries.languages_for_country(country.country_code)
            for language in ("en", *sorted(item for item in country_languages if item != "en")):
                localized_name = self._countries.localized_country_name(country.country_code, language)
                if localized_name is None:
                    if language != "en":
                        issues.append(TIAResearchDeskInputIssue(
                            code="COUNTRY_NAME_LOCALIZATION_MISSING",
                            detail=f"No localized country name is available for {country.country_code}/{language}.",
                        ))
                    continue
                localized_country_names.append(CountryLocalizedName(
                    country_code=country.country_code,
                    language=language,
                    localized_name=localized_name,
                ))

        english_terms = self._vocabulary.get("en")
        if english_terms is None:
            raise ValueError("the trusted trade vocabulary must include English")
        canonical_product_name = (
            identity.canonical_name if identity is not None else request.product.product_name
        )
        english_product_terms = self._unique((
            request.product.product_name,
            canonical_product_name,
            *(aliases_by_language.get("en", ())),
        ))
        localized_terms = [LocalizedQueryTerms(
            language="en",
            product_terms=english_product_terms,
            supplier_terms=english_terms.supplier_terms,
            source_category_terms=english_terms.source_category_terms,
        )]
        for language in sorted(local_languages):
            vocabulary = self._vocabulary.get(language)
            if vocabulary is None:
                issues.append(TIAResearchDeskInputIssue(
                    code="LOCAL_TRADE_VOCABULARY_UNAVAILABLE",
                    detail=f"No reviewed trade-search vocabulary pack is available for language {language}; English queries continue.",
                ))
                continue
            product_terms = self._unique(tuple(aliases_by_language.get(language, ())))
            if not product_terms:
                product_terms = (request.product.product_name,)
                issues.append(TIAResearchDeskInputIssue(
                    code="LOCAL_PRODUCT_ALIAS_MISSING",
                    detail=f"Language {language} uses the exact user-provided product wording with localized supplier/source terms; no translated product alias is asserted.",
                ))
            localized_terms.append(LocalizedQueryTerms(
                language=language,
                product_terms=product_terms,
                supplier_terms=vocabulary.supplier_terms,
                source_category_terms=vocabulary.source_category_terms,
            ))

        return TIAResearchDeskReferenceData(
            product_key=product_key,
            explicit_constraints=tuple(explicit_constraints),
            exploratory_signals=(),
            localized_terms=tuple(localized_terms),
            commodity_categories=commodity_categories,
            source_categories=DEFAULT_SOURCE_CATEGORIES,
            localized_country_names=tuple(localized_country_names),
            input_issues=tuple(issues),
        )

"""Dependency scan orchestration — student implementation seam."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass

from .domain import (
    CacheStatus,
    DependencyCoordinate,
    DependencyScanResult,
    FailureKind,
    PackageAssessment,
    PackageMetadata,
    ProjectScanReport,
    SourceFailure,
    SupplyChainInformation,
    Vulnerability,
)
from .errors import SourceRequestError
from .ports import AssessmentCache, PackageMetadataSource, SupplyChainSource, VulnerabilitySource
from .singleflight import SingleFlight


@dataclass(frozen=True, slots=True)
class _AssessmentLoad:
    assessment: PackageAssessment | None
    failures: tuple[SourceFailure, ...]
    from_cache: bool = False


class DependencyScanner:
    def __init__(
        self,
        *,
        metadata_source: PackageMetadataSource,
        vulnerability_source: VulnerabilitySource,
        supply_chain_source: SupplyChainSource,
        cache: AssessmentCache,
        max_concurrent_packages: int = 8,
    ) -> None:
        if max_concurrent_packages <= 0:
            raise ValueError("max_concurrent_packages must be positive")
        self._metadata_source = metadata_source
        self._vulnerability_source = vulnerability_source
        self._supply_chain_source = supply_chain_source
        self._cache = cache
        self._max_concurrent_packages = max_concurrent_packages
        self._singleflight: SingleFlight[str, _AssessmentLoad] = SingleFlight()

    async def scan(
        self, dependencies: tuple[DependencyCoordinate, ...] | list[DependencyCoordinate]
    ) -> ProjectScanReport:
        """Assess packages concurrently within the configured limit and retain input order."""
        semaphore = asyncio.Semaphore(self._max_concurrent_packages)

        async def scan_one(coordinate: DependencyCoordinate) -> DependencyScanResult:
            async with semaphore:
                return await self.assess(coordinate)

        tasks = [asyncio.create_task(scan_one(coordinate)) for coordinate in dependencies]
        try:
            results = await asyncio.gather(*tasks)
        except BaseException:
            for task in tasks:
                if not task.done():
                    task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            raise
        return ProjectScanReport(tuple(results))

    async def assess(self, coordinate: DependencyCoordinate) -> DependencyScanResult:
        """Load one assessment, coalescing concurrent misses by exact coordinate."""
        key = coordinate.cache_key
        cached = await self._cache.get(key)
        if cached is not None:
            return DependencyScanResult(coordinate, cached, (), CacheStatus.HIT)

        load, coalesced = await self._singleflight.run(key, lambda: self._load(coordinate))
        if coalesced:
            status = CacheStatus.COALESCED
        elif load.from_cache:
            status = CacheStatus.HIT
        else:
            status = CacheStatus.MISS
        return DependencyScanResult(coordinate, load.assessment, load.failures, status)

    async def _load(self, coordinate: DependencyCoordinate) -> _AssessmentLoad:
        cached = await self._cache.get(coordinate.cache_key)
        if cached is not None:
            return _AssessmentLoad(cached, (), from_cache=True)

        async def fetch_metadata() -> tuple[PackageMetadata | None, SourceFailure | None]:
            try:
                return await self._metadata_source.fetch_metadata(coordinate), None
            except SourceRequestError as error:
                return None, error.failure
            except Exception:
                return None, SourceFailure(
                    self._metadata_source.service_name,
                    FailureKind.UNEXPECTED,
                    False,
                    "source raised an unexpected error",
                )

        async def fetch_vulnerabilities() -> tuple[
            tuple[Vulnerability, ...] | None, SourceFailure | None
        ]:
            try:
                return await self._vulnerability_source.fetch_vulnerabilities(coordinate), None
            except SourceRequestError as error:
                return None, error.failure
            except Exception:
                return None, SourceFailure(
                    self._vulnerability_source.service_name,
                    FailureKind.UNEXPECTED,
                    False,
                    "source raised an unexpected error",
                )

        async def fetch_supply_chain() -> tuple[
            SupplyChainInformation | None, SourceFailure | None
        ]:
            try:
                return await self._supply_chain_source.fetch_supply_chain(coordinate), None
            except SourceRequestError as error:
                return None, error.failure
            except Exception:
                return None, SourceFailure(
                    self._supply_chain_source.service_name,
                    FailureKind.UNEXPECTED,
                    False,
                    "source raised an unexpected error",
                )

        metadata_task = asyncio.create_task(fetch_metadata())
        vulnerabilities_task = asyncio.create_task(fetch_vulnerabilities())
        supply_chain_task = asyncio.create_task(fetch_supply_chain())
        tasks = (metadata_task, vulnerabilities_task, supply_chain_task)
        try:
            (
                (metadata, metadata_failure),
                (vulnerabilities, vulnerability_failure),
                (
                    supply_chain,
                    supply_chain_failure,
                ),
            ) = await asyncio.gather(metadata_task, vulnerabilities_task, supply_chain_task)
        except BaseException:
            for task in tasks:
                if not task.done():
                    task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            raise

        failures = tuple(
            failure
            for failure in (metadata_failure, vulnerability_failure, supply_chain_failure)
            if failure is not None
        )
        assessment = None
        if metadata is not None or vulnerabilities is not None or supply_chain is not None:
            assessment = PackageAssessment(
                coordinate,
                metadata,
                vulnerabilities,
                supply_chain,
            )
        if assessment is not None and assessment.complete:
            await self._cache.put(coordinate.cache_key, assessment)
        return _AssessmentLoad(assessment, failures)

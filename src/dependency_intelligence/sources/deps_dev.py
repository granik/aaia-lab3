"""deps.dev supply-chain adapter — student implementation seam."""

from __future__ import annotations

import asyncio
from urllib.parse import quote

from dependency_intelligence.domain import (
    DependencyCoordinate,
    ServiceName,
    SupplyChainInformation,
)
from dependency_intelligence.http import JsonHttpClient
from dependency_intelligence.upstream_models import DepsGraph, DepsMetadata, parse_response


class DepsDevClient:
    service_name = ServiceName.DEPS_DEV

    def __init__(self, http: JsonHttpClient, *, base_url: str = "https://api.deps.dev") -> None:
        self._http = http
        self._base_url = base_url.rstrip("/")

    async def fetch_supply_chain(self, coordinate: DependencyCoordinate) -> SupplyChainInformation:
        """Fetch and validate package metadata and its dependency graph concurrently."""
        package = quote(coordinate.name, safe="")
        version = quote(coordinate.version, safe="")
        version_url = f"{self._base_url}/v3/systems/PYPI/packages/{package}/versions/{version}"
        graph_url = f"{version_url}:dependencies"

        metadata_data, graph_data = await asyncio.gather(
            self._http.request_json(self.service_name, "GET", version_url),
            self._http.request_json(self.service_name, "GET", graph_url),
        )
        metadata = parse_response(DepsMetadata, metadata_data, self.service_name)
        graph = parse_response(DepsGraph, graph_data, self.service_name)

        return SupplyChainInformation(
            licenses=tuple(metadata.licenses),
            direct_dependency_count=sum(node.relation == "DIRECT" for node in graph.nodes),
            published_at=metadata.published_at,
        )

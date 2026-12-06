"""PyPI package-metadata adapter — student implementation seam."""

from __future__ import annotations

from dependency_intelligence.domain import DependencyCoordinate, PackageMetadata, ServiceName
from dependency_intelligence.http import JsonHttpClient
from dependency_intelligence.upstream_models import PyPIResponse, parse_response


class PyPIClient:
    service_name = ServiceName.PYPI

    def __init__(self, http: JsonHttpClient, *, base_url: str = "https://pypi.org") -> None:
        self._http = http
        self._base_url = base_url.rstrip("/")

    async def fetch_metadata(self, coordinate: DependencyCoordinate) -> PackageMetadata:
        """Fetch and validate the latest PyPI package metadata."""
        response = await self._http.request_json(
            self.service_name,
            "GET",
            f"{self._base_url}/pypi/{coordinate.name}/json",
        )
        parsed = parse_response(PyPIResponse, response, self.service_name)
        return PackageMetadata(
            latest_version=parsed.info.version,
            requires_python=parsed.info.requires_python,
        )

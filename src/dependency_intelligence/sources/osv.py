"""OSV vulnerability adapter — student implementation seam."""

from __future__ import annotations

from dependency_intelligence.advisories import merge_advisories
from dependency_intelligence.domain import DependencyCoordinate, ServiceName, Vulnerability
from dependency_intelligence.http import JsonHttpClient
from dependency_intelligence.upstream_models import OSVResponse, parse_response


class OSVClient:
    service_name = ServiceName.OSV

    def __init__(self, http: JsonHttpClient, *, base_url: str = "https://api.osv.dev") -> None:
        self._http = http
        self._base_url = base_url.rstrip("/")

    async def fetch_vulnerabilities(
        self, coordinate: DependencyCoordinate
    ) -> tuple[Vulnerability, ...]:
        """Fetch and merge OSV advisories for the exact PyPI coordinate."""
        response = await self._http.request_json(
            self.service_name,
            "POST",
            f"{self._base_url}/v1/query",
            json={
                "package": {"name": coordinate.name, "ecosystem": "PyPI"},
                "version": coordinate.version,
            },
        )
        parsed = parse_response(OSVResponse, response, self.service_name)
        candidates = [
            Vulnerability(
                identifier=entry.id,
                aliases=tuple(entry.aliases),
                summary=entry.summary,
            )
            for entry in parsed.vulns
        ]
        return merge_advisories(candidates)

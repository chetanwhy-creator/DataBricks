"""Names and paths used by every notebook, kept in one place."""
import os
from dataclasses import dataclass

# On Databricks, Unity Catalog volumes are always mounted at /Volumes.
# The local test runner overrides this so the same code runs on a laptop.
VOLUME_BASE = os.environ.get("LOCAL_VOLUME_BASE", "/Volumes")


@dataclass(frozen=True)
class Config:
    catalog: str = "workspace"
    schema_prefix: str = "demo"

    def schema(self, layer: str) -> str:
        """config.schema('silver') -> workspace.pbm_silver"""
        return f"{self.catalog}.{self.schema_prefix}_{layer}"

    def table(self, layer: str, name: str) -> str:
        """config.table('silver', 'claims') -> workspace.pbm_silver.claims"""
        return f"{self.schema(layer)}.{name}"

    @property
    def landing(self) -> str:
        """Volume folder where source files arrive."""
        return f"{VOLUME_BASE}/{self.catalog}/{self.schema_prefix}_bronze/landing"

    @property
    def checkpoints(self) -> str:
        """Volume folder where Auto Loader remembers which files it has read."""
        return f"{VOLUME_BASE}/{self.catalog}/{self.schema_prefix}_bronze/checkpoints"

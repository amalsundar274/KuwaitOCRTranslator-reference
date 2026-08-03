"""Data structures shared between the UI and processing modules."""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class DocumentRecord:
    path: Path
    processable_path: Path | None = None
    pages: int | None = None
    searchable: bool | None = None
    status: str = "Queued"
    details: str = "Waiting to be scanned"
    # The top-level folder the user added (None if a single file was added).
    source_root: Path | None = None

    @property
    def filename(self) -> str:
        return self.path.name

    def mirrored_destination(self, base_output: Path, suffix: str) -> Path:
        """Return the mirrored output path that preserves the source folder structure.

        If this document came from a folder (source_root is set), the output is:
            <source_root.parent>/<source_root.name>_Processed/<relative_subpath>/<stem><suffix>

        If the document was added as a standalone file, the output falls back to:
            <base_output>/<stem><suffix>

        The destination's parent directories are created automatically.
        """
        if self.source_root is not None:
            try:
                relative = self.path.relative_to(self.source_root)
            except ValueError:
                relative = Path(self.path.name)
            processed_root = self.source_root.parent / f"{self.source_root.name}_Processed"
            destination = processed_root / relative.parent / f"{self.path.stem}{suffix}"
        else:
            destination = base_output / f"{self.path.stem}{suffix}"
        destination.parent.mkdir(parents=True, exist_ok=True)
        return destination

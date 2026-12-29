"""Bounded Parquet output with consistent types even for all-null batches."""

from itertools import islice
from tempfile import TemporaryDirectory


def write(path, fields, rows):
    import pyarrow as pa
    import pyarrow.parquet as pq

    text = {
        "spot_key",
        "device",
        "feature_id",
        "unit",
        "quantity",
        "obs_type",
        "feature",
        "quality_flags",
        "area_method",
    }
    integers = {
        "harpnum",
        "noaa",
        "spot_id",
        "parent_spot_id",
        "n_pixels",
        "n_valid",
        "umbra_count",
        "touches_boundary",
        "has_umbra",
        "spots",
        "umbrae",
        "unsplit_spots",
    }

    def dtype(name):
        if name == "time":
            return pa.timestamp("us", tz="UTC")
        if name in text:
            return pa.string()
        if name in integers:
            return pa.int64()
        return pa.float64()

    schema = pa.schema([(k, dtype(k)) for k in fields])
    from datetime import datetime

    from pandas import isna

    def convert(k, x):
        if isna(x):
            return None
        if k == "time" and isinstance(x, str):
            return datetime.fromisoformat(x)
        return x

    rows = iter(rows)
    with TemporaryDirectory(dir=path.parent) as directory:
        from pathlib import Path

        temporary = Path(directory) / path.name
        with pq.ParquetWriter(temporary, schema, compression="zstd") as writer:
            while batch := list(islice(rows, 4096)):
                records = [
                    {k: convert(k, v) for k, v in zip(fields, row, strict=True)} for row in batch
                ]
                writer.write_table(pa.Table.from_pylist(records, schema=schema))
        temporary.replace(path)
    return path

"""Anti-leakage chronological validation helpers for time-ordered traffic data."""


def chronological_split_indices(total_rows: int, train_ratio: float = 0.8) -> tuple[int, int]:
    if total_rows < 10:
        raise ValueError("Need at least 10 rows for chronological holdout.")
    split_idx = int(total_rows * train_ratio)
    return split_idx, total_rows - split_idx

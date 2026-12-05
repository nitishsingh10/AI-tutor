"""Security & correctness tests for the optional isolated Binary Search code sandbox."""

from app.engines.sandbox import run_binary_search_sandbox
from app.modules.binary_search.module import BinarySearchModule


def test_sandbox_passes_valid_binary_search():
    cases = BinarySearchModule().get_concept_card().optional_coding_test_cases
    valid_code = """
def binary_search(arr, target):
    low = 0
    high = len(arr) - 1
    while low <= high:
        mid = (low + high) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1
"""
    res = run_binary_search_sandbox(valid_code, cases)
    assert res.accepted is True
    assert res.passed_count == len(cases)


def test_sandbox_blocks_imports_and_dangerous_calls():
    cases = BinarySearchModule().get_concept_card().optional_coding_test_cases
    for malicious in (
        "import os\ndef binary_search(arr, target): return 0",
        "def binary_search(arr, target):\n    open('/etc/passwd')\n    return 0",
        "def binary_search(arr, target):\n    while True: pass",
    ):
        res = run_binary_search_sandbox(malicious, cases, timeout_seconds=0.8)
        assert res.accepted is False
        assert res.error is not None

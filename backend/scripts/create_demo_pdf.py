"""Generate a sample multi-page DSA Binary Search PDF for local testing and hackathon demos."""
from pathlib import Path
import pymupdf


def main() -> None:
    out_path = Path(__file__).resolve().parents[2] / "demo_dsa_binary_search_notes.pdf"
    doc = pymupdf.open()

    pages = [
        (
            "DSA Lecture Notes - Page 1: Searching Algorithms & Preconditions\n\n"
            "1. Linear Search inspects elements sequentially from index 0 to n-1 in O(n) worst-case time.\n"
            "2. Binary Search operates only on a sorted array (monotonic order). Because the array is sorted, "
            "comparing the target against the middle element allows discarding half of the remaining search space.\n"
            "3. Time Complexity: O(log n) because the interval length halves on every iteration. Space Complexity: O(1) iterative."
        ),
        (
            "DSA Lecture Notes - Page 2: Midpoint Calculation & Loop Termination\n\n"
            "1. Midpoint Formula: Prefer mid = low + (high - low) // 2 rather than (low + high) // 2 in fixed-width integer languages "
            "to prevent signed integer overflow when low and high are large.\n"
            "2. Loop Condition: while low <= high ensures a single-element interval (low == high) is still inspected.\n"
            "3. Pointer Updates: Updating low = mid + 1 when arr[mid] < target and high = mid - 1 when arr[mid] > target "
            "strictly shrinks the search interval. Setting low = mid instead of low = mid + 1 can cause an infinite loop when low == mid."
        ),
        (
            "DSA Lecture Notes - Page 3: Common Off-by-One Misconceptions\n\n"
            "1. Initializing high = len(arr) instead of len(arr) - 1 without adjusting the loop guard causes an IndexError on the right boundary.\n"
            "2. Returning -1 outside the while loop guarantees a consistent sentinel when the target is absent."
        ),
    ]

    for content in pages:
        page = doc.new_page()
        page.insert_text((54, 64), content, fontsize=11)

    doc.save(str(out_path))
    doc.close()
    print(f"Created sample PDF at: {out_path}")


if __name__ == "__main__":
    main()


from capacity_service import CapacityService

def test_hard_limit():
    cases = [
        {
            "name": "TOTAL LIMIT",
            "total": 501,
            "position": 10,
            "total_capacity": 500,
            "position_capacity": 20,
            "hard_limit": True,
            "expected": False
        },
        {
            "name": "POSITION LIMIT",
            "total": 100,
            "position": 21,
            "total_capacity": 500,
            "position_capacity": 20,
            "hard_limit": True,
            "expected": False
        },
        {
            "name": "SOFT LIMIT",
            "total": 501,
            "position": 21,
            "total_capacity": 500,
            "position_capacity": 20,
            "hard_limit": False,
            "expected": True
        },
        {
            "name": "NORMAL RESERVATION",
            "total": 100,
            "position": 10,
            "total_capacity": 500,
            "position_capacity": 20,
            "hard_limit": True,
            "expected": True
        }
    ]

    for case in cases:
        result = CapacityService.evaluate_capacity(
            new_total_people=case["total"],
            new_position_people=case["position"],
            total_capacity=case["total_capacity"],
            position_capacity=case["position_capacity"],
            hard_limit=case["hard_limit"],
            warning_percentage=90
        )

        passed = result["allowed"] == case["expected"]

        print(
            case["name"],
            "PASS" if passed else "FAIL"
        )

        assert passed, f"FAILED: {case['name']}"

if __name__ == "__main__":
    test_hard_limit()

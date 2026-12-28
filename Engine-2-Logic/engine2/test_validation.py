
from calculations import calculate_utilization
from expiry import get_expiry_status
from reports import generate_report


print("ENGINE 2 VALIDATION TESTS")
print("==========================")


# Test 1: Invalid negative quantity
print("\nTEST 1: Negative quantity")

try:
    calculate_utilization({
        "quantity_purchased": -10,
        "quantity_assigned": 5,
        "quantity_in_use": 3
    })
except ValueError as error:
    print("PASSED:", error)


# Test 2: In-use licenses greater than assigned
print("\nTEST 2: In-use greater than assigned")

try:
    calculate_utilization({
        "quantity_purchased": 100,
        "quantity_assigned": 20,
        "quantity_in_use": 30
    })
except ValueError as error:
    print("PASSED:", error)


# Test 3: Zero purchased licenses
print("\nTEST 3: Zero purchased licenses")

result = calculate_utilization({
    "quantity_purchased": 0,
    "quantity_assigned": 0,
    "quantity_in_use": 0
})

print("Utilization:", result["utilization_percentage"], "%")
print("Assignment:", result["assignment_percentage"], "%")


# Test 4: Invalid expiry date
print("\nTEST 4: Invalid expiry date")

try:
    get_expiry_status("invalid-date")
except ValueError as error:
    print("PASSED:", error)


# Test 5: Empty report
print("\nTEST 5: Empty report")

report = generate_report([])

print("Total licenses:", report["summary"]["total_licenses"])
print("Total purchased:", report["summary"]["total_purchased"])
print("Total utilization:", report["summary"]["overall_utilization_percentage"], "%")


print("\nVALIDATION TESTS COMPLETED")

"""Print expired license report from MySQL."""

from database.crud import get_expired_licenses


def main():
    reports = get_expired_licenses()
    print("\nEXPIRED LICENSE REPORT")
    print("=" * 60)
    if reports:
        for report in reports:
            print("License ID:", report["license_id"])
            print("Product:", report["product_name"])
            print("Vendor:", report["vendor"])
            print("Purchased Quantity:", report["purchased_qty"])
            print("Purchase Date:", report["purchase_date"])
            print("Expiry Date:", report["expiry_date"])
            print("-" * 60)
    else:
        print("No expired licenses found.")


if __name__ == "__main__":
    main()

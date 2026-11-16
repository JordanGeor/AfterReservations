
from collections import defaultdict

from firebase_service import FirebaseService


def check_night_totals():
    db = FirebaseService.get_db()

    nights = db.collection("nights").stream()

    checked = 0
    mismatches = 0

    for night_doc in nights:
        checked += 1

        night_id = night_doc.id
        night_data = night_doc.to_dict() or {}

        stored_total = night_data.get("total_people", 0)
        stored_positions = night_data.get(
            "position_totals", {}
        )

        calculated_total = 0
        calculated_positions = defaultdict(int)
        invalid_reservations = []

        reservations = (
            night_doc.reference
            .collection("reservations")
            .stream()
        )

        for reservation_doc in reservations:
            reservation = reservation_doc.to_dict() or {}

            people = reservation.get("people")
            position_id = reservation.get("position_id")

            if (
                type(people) is not int
                or people < 1
                or not isinstance(position_id, str)
                or not position_id.strip()
            ):
                invalid_reservations.append(
                    reservation_doc.id
                )
                continue

            calculated_total += people
            calculated_positions[position_id] += people

        calculated_positions = dict(
            calculated_positions
        )

        stored_nonzero = {
            key: value
            for key, value in stored_positions.items()
            if value != 0
        }

        if (
            stored_total != calculated_total
            or stored_nonzero != calculated_positions
            or invalid_reservations
        ):
            mismatches += 1

            print(f"\nΑΣΥΜΦΩΝΙΑ: {night_id}")
            print(f"  Αποθηκευμένο σύνολο: {stored_total}")
            print(f"  Υπολογισμένο σύνολο: {calculated_total}")
            print(f"  Αποθηκευμένα πόστα: {stored_nonzero}")
            print(f"  Υπολογισμένα πόστα: {calculated_positions}")

            if invalid_reservations:
                print(
                    "  Μη έγκυρες κρατήσεις:",
                    invalid_reservations
                )
        else:
            print(f"OK: {night_id}")

    print("\n--- ΑΠΟΤΕΛΕΣΜΑ ---")
    print(f"Βραδιές που ελέγχθηκαν: {checked}")
    print(f"Βραδιές με ασυμφωνίες: {mismatches}")


if __name__ == "__main__":
    check_night_totals()

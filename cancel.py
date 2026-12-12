
import os
from datetime import datetime

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pharmacy.txt")
TIME_FORMAT = "%Y-%m-%d %H:%M"
CANCELLABLE = ["Booked", "Packed", "Out for Delivery"]
def load_data():
    """Read pharmacy.txt and return (slots, bookings). Bad lines are skipped with a warning."""
    slots, bookings = {}, []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            for number, line in enumerate(f, start=1):
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split("|")
                try:
                    if parts[0] == "SLOT":
                        slots[parts[1]] = {
                            "time": datetime.strptime(parts[2], TIME_FORMAT),
                            "capacity": int(parts[3]),
                            "booked": int(parts[4]),
                        }
                    elif parts[0] == "BOOKING":
                        bookings.append({
                            "id": parts[1], "customer": parts[2], "medicine": parts[3],
                            "amount": float(parts[4]), "slot": parts[5],
                            "status": parts[6], "refund": float(parts[7]),
                        })
                    else:
                        print(f"Warning: line {number} ignored (unknown record type).")
                except (IndexError, ValueError):
                    print(f"Warning: line {number} ignored (wrong format).")
    except FileNotFoundError:
        print("Error: pharmacy.txt not found. Keep it in the same folder as the program.")
    except OSError as err:
        print("Error: could not read the data file:", err)
    return slots, bookings


def save_data(slots, bookings):
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            f.write("# Pharmacy Home-Delivery Booking - SAMPLE DATA ONLY (made-up records)\n")
            f.write("# SLOT|slot_id|slot_time (YYYY-MM-DD HH:MM)|capacity|booked\n")
            f.write("# BOOKING|booking_id|customer|medicine|amount (Rs)|slot_id|status|refund (Rs)\n")
            f.write("# status: Booked / Packed / Out for Delivery / Delivered / Opened / Cancelled\n")
            for sid, s in slots.items():
                f.write(f"SLOT|{sid}|{s['time'].strftime(TIME_FORMAT)}|{s['capacity']}|{s['booked']}\n")
            for b in bookings:
                f.write(f"BOOKING|{b['id']}|{b['customer']}|{b['medicine']}|{b['amount']:.2f}"
                        f"|{b['slot']}|{b['status']}|{b['refund']:.2f}\n")
        return True
    except OSError as err:
        print("Error: could not save the data file:", err)
        return False
def find_booking(bookings, booking_id):
    booking_id = booking_id.strip().upper()
    for b in bookings:
        if b["id"].upper() == booking_id:
            return b
    return None


def time_left_hours(slot_time, now):
    return (slot_time - now).total_seconds() / 3600


def format_time_left(hours):
    if hours <= 0:
        return "0 (slot time has passed)"
    total_minutes = int(hours * 60)
    days, rest = divmod(total_minutes, 24 * 60)
    h, m = divmod(rest, 60)
    parts = []
    if days:
        parts.append(f"{days} day{'s' if days > 1 else ''}")
    parts.append(f"{h} h {m} min")
    return " ".join(parts)


def calculate_refund(booking, hours_left):
    status = booking["status"]
    if status == "Cancelled":
        return False, 0, "This booking is already cancelled."
    if status == "Opened":
        return False, 0, "Medicines are opened - opened medicines cannot be returned or refunded."
    if status == "Delivered":
        return False, 0, "Order is already delivered - it cannot be cancelled online."
    if hours_left <= 0:
        return False, 0, "The delivery slot time has already passed."
    if status == "Booked":
        return True, 100, "Cancelled before packing - full refund."
    if status == "Packed":
        if hours_left >= 4:
            return True, 50, "Already packed, 4 h or more left - 50% refund."
        return True, 25, "Already packed, less than 4 h left - 25% refund."
    if status == "Out for Delivery":
        return True, 0, "Out for delivery - no refund."
    return False, 0, f"Unknown status '{status}'."


def free_slot(slots, slot_id):
    if slot_id in slots and slots[slot_id]["booked"] > 0:
        slots[slot_id]["booked"] -= 1
        return True
    return False


def cancel_booking(slots, bookings, booking_id, now):
    booking = find_booking(bookings, booking_id)
    if booking is None:
        return False, f"No booking found with ID '{booking_id.strip()}'."

    slot = slots.get(booking["slot"])
    hours_left = time_left_hours(slot["time"], now) if slot else 0
    can_cancel, percent, reason = calculate_refund(booking, hours_left)
    if not can_cancel:
        return False, "Cannot cancel: " + reason

    refund = round(booking["amount"] * percent / 100, 2)
    old_slot = booking["slot"]
    free_slot(slots, old_slot)
    booking["status"] = "Cancelled"
    booking["refund"] = refund
    booking["slot"] = "-"
    if not save_data(slots, bookings):
        return False, "Cancellation done in memory but could not be saved to the file."
    return True, (f"Booking {booking['id']} cancelled. {reason}\n"
                  f"   Refund: Rs {refund:.2f} of Rs {booking['amount']:.2f}\n"
                  f"   Slot {old_slot} freed.")

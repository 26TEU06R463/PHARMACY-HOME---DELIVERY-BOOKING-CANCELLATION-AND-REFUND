
from datetime import datetime
import cancel

current_time = None


def now():
    return current_time if current_time else datetime.now().replace(second=0, microsecond=0)


def show_bookings(bookings, slots):
    print(f"\n{'ID':<6}{'Customer':<15}{'Medicine':<26}{'Amount':>8}  {'Slot time':<17}{'Status':<17}{'Refund':>7}")
    print("-" * 100)
    for b in bookings:
        slot = slots.get(b["slot"])
        slot_text = slot["time"].strftime(cancel.TIME_FORMAT) if slot else "-"
        print(f"{b['id']:<6}{b['customer']:<15}{b['medicine']:<26}{b['amount']:>8.2f}  "
              f"{slot_text:<18}{b['status']:<17}{b['refund']:>7.2f}")


def show_slots(slots):
    print(f"\n{'Slot':<6}{'Time':<18}{'Booked/Capacity':<17}Availability")
    print("-" * 55)
    for sid, s in slots.items():
        free = s["capacity"] - s["booked"]
        if s["time"] <= now():
            note = "Past"
        elif free == 0:
            note = "FULL"
        else:
            note = f"{free} free"
        print(f"{sid:<6}{s['time'].strftime(cancel.TIME_FORMAT):<18}"
              f"{s['booked']}/{s['capacity']:<14}{note}")


def preview_refund(bookings, slots):
    booking_id = input("Enter booking ID: ")
    b = cancel.find_booking(bookings, booking_id)
    if b is None:
        print(f"No booking found with ID '{booking_id.strip()}'.")
        return
    slot = slots.get(b["slot"])
    hours = cancel.time_left_hours(slot["time"], now()) if slot else 0
    ok, percent, reason = cancel.calculate_refund(b, hours)
    print(f"\nBooking {b['id']} - {b['customer']} - {b['medicine']} (Status: {b['status']})")
    print("Time left for delivery:", cancel.format_time_left(hours) if slot else "-")
    if ok:
        print(f"Refund if cancelled now: {percent}% = Rs {b['amount'] * percent / 100:.2f}")
    print("Note:", reason)


def set_demo_time():
    global current_time
    text = input("Enter demo time as YYYY-MM-DD HH:MM (or press Enter to use the real clock): ").strip()
    if text == "":
        current_time = None
        print("Using the real clock.")
        return
    try:
        current_time = datetime.strptime(text, cancel.TIME_FORMAT)
        print("Demo time set to", current_time.strftime(cancel.TIME_FORMAT))
    except ValueError:
        print("Wrong format. Example: 2026-12-10 08:30")


def main():
    slots, bookings = cancel.load_data()
    if not bookings:
        print("No bookings loaded. Program cannot continue.")
        return
    print("=== Pharmacy Home-Delivery: Cancellation and Refund ===")
    while True:
        print("\nCurrent time:", now().strftime(cancel.TIME_FORMAT))
        print("1. View all bookings")
        print("2. Check refund (preview, no change)")
        print("3. Cancel a booking")
        print("4. View delivery slots")
        print("5. Set demo time (for testing)")
        print("6. Exit")
        try:
            choice = int(input("Choose 1-6: "))
        except ValueError:
            print("Please type a number from 1 to 6.")
            continue
        except (EOFError, KeyboardInterrupt):
            print("\nProgram closed.")
            break

        try:
            if choice == 1:
                show_bookings(bookings, slots)
            elif choice == 2:
                preview_refund(bookings, slots)
            elif choice == 3:
                ok, message = cancel.cancel_booking(slots, bookings, input("Enter booking ID: "), now())
                print(("OK: " if ok else "") + message)
            elif choice == 4:
                show_slots(slots)
            elif choice == 5:
                set_demo_time()
            elif choice == 6:
                print("Thank you. Goodbye!")
                break
            else:
                print("Choose a number between 1 and 6.")
        except (EOFError, KeyboardInterrupt):
            print("\nProgram closed.")
            break
        except Exception as err:  
            print("Something went wrong:", err)


if __name__ == "__main__":
    main()

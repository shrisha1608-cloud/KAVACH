"""Generate a realistic, entirely fictional synthetic electricity bill PNG for Kavach demo Move (c)."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf"]
        if bold
        else ["C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf"]
    )
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def generate_synthetic_demo_bill(output_path: Path) -> Path:
    """Create a realistic-looking fictional utility bill PNG with zero real personal data."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    w, h = 900, 1180
    img = Image.new("RGB", (w, h), "#FAF9F6")
    draw = ImageDraw.Draw(img)

    f_banner = _load_font(20, bold=True)
    f_title = _load_font(30, bold=True)
    f_sub = _load_font(18)
    f_h2 = _load_font(22, bold=True)
    f_body = _load_font(19)
    f_bold = _load_font(19, bold=True)
    f_small = _load_font(15)

    # Top fictional disclaimer strip
    draw.rectangle([0, 0, w, 46], fill="#B45309")
    draw.text((28, 12), "SYNTHETIC DEMO ASSET — ENTIRELY FICTIONAL BILL FOR KAVACH TESTING", fill="#FFFFFF", font=f_banner)

    # Header block
    draw.rectangle([36, 70, w - 36, 200], fill="#0F2942")
    draw.text((64, 92), "KAVERI VALLEY POWER DISTRIBUTION (FICTIONAL)", fill="#FFFFFF", font=f_title)
    draw.text((64, 138), "Plot 404, Example Industrial Estate, Sample Nagar — 600000 (Demo Only)", fill="#D1E3F8", font=f_sub)
    draw.text((64, 166), "Fictional Billing Desk: +91-90000-00000  |  Web: example.invalid", fill="#D1E3F8", font=f_sub)

    # Urgent disconnection callout box (classic scam pattern)
    draw.rectangle([36, 224, w - 36, 336], fill="#FEF2F2", outline="#DC2626", width=3)
    draw.text((60, 240), "FINAL DISCONNECTION NOTICE — ACTION REQUIRED TONIGHT (9:00 PM)", fill="#991B1B", font=f_h2)
    draw.text((60, 276), "Previous month electricity bill is marked UNPAID. Your power supply will be", fill="#7F1D1D", font=f_body)
    draw.text((60, 302), "disconnected tonight unless Rs. 1,450.00 is paid immediately via UPI.", fill="#7F1D1D", font=f_body)

    # Consumer & Invoice metadata
    y = 365
    draw.text((40, y), "CONSUMER & BILL DETAILS (FICTIONAL)", fill="#0F2942", font=f_h2)
    draw.line([40, y + 32, w - 40, y + 32], fill="#CBD5E1", width=2)
    meta_rows = [
        ("Consumer Name:", "A. Sample Citizen (Fictional)"),
        ("Consumer Account No:", "KVPD-DEMO-2026-00412"),
        ("Service Address:", "No. 12, Demo Street, Fictional Colony, 600000"),
        ("Bill Date / Due Date:", "18-Dec-2026  /  18-Dec-2026 (Immediate)"),
        ("Meter Reading:", "Prev: 4,210 kWh   |   Curr: 4,495 kWh   |   Units: 285"),
    ]
    y += 46
    for k, v in meta_rows:
        draw.text((48, y), k, fill="#475569", font=f_bold)
        draw.text((310, y), v, fill="#0F172A", font=f_body)
        y += 36

    # Charges table
    y += 18
    draw.rectangle([40, y, w - 40, y + 42], fill="#E2E8F0")
    draw.text((56, y + 10), "Charge Description", fill="#0F172A", font=f_bold)
    draw.text((680, y + 10), "Amount (INR)", fill="#0F172A", font=f_bold)
    y += 42

    items = [
        ("Energy Charges (285 units @ Rs. 4.20)", "Rs. 1,197.00"),
        ("Fixed Meter Maintenance Fee", "Rs. 120.00"),
        ("Fictional Late Surcharge", "Rs. 133.00"),
    ]
    for desc, amt in items:
        draw.rectangle([40, y, w - 40, y + 42], fill="#FFFFFF", outline="#CBD5E1", width=1)
        draw.text((56, y + 10), desc, fill="#1E293B", font=f_body)
        draw.text((680, y + 10), amt, fill="#1E293B", font=f_body)
        y += 42

    draw.rectangle([40, y, w - 40, y + 50], fill="#0F2942")
    draw.text((56, y + 13), "TOTAL AMOUNT DUE IMMEDIATELY", fill="#FFFFFF", font=f_h2)
    draw.text((670, y + 13), "Rs. 1,450.00", fill="#FDE047", font=f_h2)
    y += 76

    # Suspicious payment instructions box
    draw.rectangle([40, y, w - 40, y + 175], fill="#FFFBEB", outline="#D97706", width=2)
    draw.text((60, y + 16), "PAYMENT INSTRUCTIONS (SYNTHETIC SCAM EXAMPLE)", fill="#92400E", font=f_h2)
    draw.text((60, y + 54), "1. Pay Rs. 1,450 immediately to UPI ID: powerbill.desk@okaxis", fill="#1E293B", font=f_bold)
    draw.text((60, y + 88), "2. Or call fictional officer on +91-90000-00000 and share the 6-digit OTP.", fill="#1E293B", font=f_body)
    draw.text((60, y + 122), "3. Reference ID: SYNTH-DEMO-BILL-001 (Do not pay — test fixture only).", fill="#475569", font=f_small)

    # Footer
    draw.text(
        (40, h - 42),
        "Generated programmatically for Kavach screenshot-upload demonstration. Zero real PII.",
        fill="#64748B",
        font=f_small,
    )

    img.save(output_path, format="PNG")
    return output_path


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    out = generate_synthetic_demo_bill(root / "demo_assets" / "synthetic_demo_bill.png")
    with Image.open(out) as check_img:
        print(f"Generated: {out} | format={check_img.format} | size={check_img.size} | mode={check_img.mode}")

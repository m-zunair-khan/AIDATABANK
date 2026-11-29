"""
Currency definitions and baseline USD-relative exchange rates (used as offline fallback
when the live exchange rate API is unreachable).
"""

CURRENCIES = {
    "USD ($)": {"symbol": "$", "rate": 1.0, "code": "USD", "name": "US Dollar"},
    "PKR (Rs)": {"symbol": "Rs", "rate": 278.5, "code": "PKR", "name": "Pakistani Rupee"},
    "EUR (€)": {"symbol": "€", "rate": 0.92, "code": "EUR", "name": "Euro"},
    "GBP (£)": {"symbol": "£", "rate": 0.79, "code": "GBP", "name": "British Pound"},
    "INR (₹)": {"symbol": "₹", "rate": 84.5, "code": "INR", "name": "Indian Rupee"},
    "AED (AED)": {"symbol": "AED", "rate": 3.67, "code": "AED", "name": "UAE Dirham"},
    "SAR (SAR)": {"symbol": "SAR", "rate": 3.75, "code": "SAR", "name": "Saudi Riyal"},
    "CAD (C$)": {"symbol": "C$", "rate": 1.38, "code": "CAD", "name": "Canadian Dollar"},
    "AUD (A$)": {"symbol": "A$", "rate": 1.53, "code": "AUD", "name": "Australian Dollar"},
    "JPY (¥)": {"symbol": "¥", "rate": 154.5, "code": "JPY", "name": "Japanese Yen"},
    "CNY (¥)": {"symbol": "¥", "rate": 7.24, "code": "CNY", "name": "Chinese Yuan"},
    "CHF (Fr)": {"symbol": "CHF", "rate": 0.88, "code": "CHF", "name": "Swiss Franc"},
    "SGD (S$)": {"symbol": "S$", "rate": 1.34, "code": "SGD", "name": "Singapore Dollar"},
    "HKD (HK$)": {"symbol": "HK$", "rate": 7.78, "code": "HKD", "name": "Hong Kong Dollar"},
    "KRW (₩)": {"symbol": "₩", "rate": 1395.0, "code": "KRW", "name": "South Korean Won"},
}

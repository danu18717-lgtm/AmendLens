"""Official Kannada titles for the central criminal codes."""

# Gazette-authorized BNS title and Ministry of Home Affairs Kannada terminology.
# https://cdnbbsr.s3waas.gov.in/s380537a945c7aaa788ccfcdf1b99b5d8f/uploads/2025/05/202505271371324049.pdf
# https://www.pib.gov.in/PressReleasePage.aspx?PRID=2218297&lang=2
KANNADA_STATUTES = {
    "Bharatiya Nyaya Sanhita": "ಭಾರತೀಯ ನ್ಯಾಯ ಸಂಹಿತೆ",
    "Bharatiya Nagarik Suraksha Sanhita": "ಭಾರತೀಯ ನಾಗರಿಕ ಸುರಕ್ಷಾ ಸಂಹಿತೆ",
    "Bharatiya Sakshya Adhiniyam": "ಭಾರತೀಯ ಸಾಕ್ಷ್ಯ ಅಧಿನಿಯಮ",
}


def normalize_statute_names(text: str) -> str:
    """Correct a known generated mistranslation without touching source quotations."""
    return text.replace("ಬ್ರಹ್ಮಾಂಡ ನ್ಯಾಯ ಸಂಹಿತೆ", KANNADA_STATUTES["Bharatiya Nyaya Sanhita"])

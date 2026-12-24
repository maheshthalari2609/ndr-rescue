"""G2: settings per brand. A brand that is not listed gets DEFAULT.
To limit a brand, add for example:
    "SomeBrand": {"actions": ["reattempt", "rto"], "languages": ["en", "hi"]}"""

DEFAULT = {"tone": "formal",
           "actions": ["reattempt", "address_update", "prepaid", "rto"],
           "languages": ["en", "hi", "ta", "hinglish"]}

BRANDS = {
    "boAt": {"tone": "friendly"},
    "Sugar Cosmetics": {"tone": "friendly"},
}


def settings_for(brand):
    return {**DEFAULT, **BRANDS.get(brand, {})}


def language_for(brand, language):
    """Keep the customer's language if the brand supports it."""
    allowed = settings_for(brand)["languages"]
    return language if language in allowed else allowed[0]

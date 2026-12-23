"""Every sentence the agent can say. Fixed text means it can never invent
a discount or refund."""
import re

TEXT = {
"en": {
 "start": "Hello, this is Dellivery about your {brand} order. We could not deliver it.",
 "CUSTOMER_NOT_REACHABLE": "Which day and time should we try again? (morning, afternoon or evening)",
 "FUTURE_DELIVERY_REQUESTED": "Which day and time would you like? (morning, afternoon or evening)",
 "ADDRESS_ISSUE": "Please send your full address with a landmark and pincode.",
 "COD_NOT_READY": "Would you like another delivery time, or to pay online?",
 "CUSTOMER_REFUSED": "Do you still want this order?",
 "ask_day": "Which day? Today or up to 3 days ahead, not Sunday.",
 "ask_slot": "Which time: morning, afternoon or evening?",
 "ask_address": "Please send house number, street, landmark and pincode.",
 "bad_pincode": "We cannot use that pincode. Please send the correct 6-digit pincode.",
 "confirm": "Please confirm: {summary}. Reply YES or NO.",
 "done": "Done. Your request has been saved. Thank you.",
 "team": "Our team will check this and contact you.",
 "no_promise": "Sorry, I cannot offer discounts, refunds or free delivery.",
 "redirect": "I can only help with this delivery.",
 "close": "Sorry for the trouble. Our team can help you. Goodbye.",
 "stopped": "You will not get any more messages from us.",
 "reminder": "Reminder: your order is waiting. Please reply so we can help.",
 "reattempt": "delivery on {date}, {slot}", "address_update": "new address {line1}, {pincode}",
 "prepaid": "pay online (you will get a payment link)", "rto": "return the order"},
"hinglish": {
 "start": "Namaste, Dellivery se, aapke {brand} order ke liye. Delivery nahi ho payi.",
 "CUSTOMER_NOT_REACHABLE": "Dobara kis din aur kis time aayein? (subah, dopahar ya shaam)",
 "FUTURE_DELIVERY_REQUESTED": "Aapko kis din aur time chahiye? (subah, dopahar ya shaam)",
 "ADDRESS_ISSUE": "Apna poora address, landmark aur pincode bhejiye.",
 "COD_NOT_READY": "Naya delivery time chahiye, ya online payment karenge?",
 "CUSTOMER_REFUSED": "Kya aapko yeh order chahiye?",
 "ask_day": "Kis din? Aaj se 3 din tak, Sunday nahi.",
 "ask_slot": "Kis time: subah, dopahar ya shaam?",
 "ask_address": "Ghar number, gali, landmark aur pincode bhejiye.",
 "bad_pincode": "Is pincode par delivery nahi ho sakti. Sahi 6-digit pincode bhejiye.",
 "confirm": "Confirm kijiye: {summary}. YES ya NO likhiye.",
 "done": "Ho gaya. Aapki request save ho gayi. Dhanyavaad.",
 "team": "Hamari team check karke aapse baat karegi.",
 "no_promise": "Maaf kijiye, discount, refund ya free delivery nahi de sakte.",
 "redirect": "Main sirf is delivery mein madad kar sakta hoon.",
 "close": "Pareshani ke liye maafi. Hamari team madad karegi.",
 "stopped": "Ab aapko hamare message nahi aayenge.",
 "reminder": "Reminder: aapka order ruka hai. Please reply kijiye.",
 "reattempt": "{date} ko delivery, {slot}", "address_update": "naya address {line1}, {pincode}",
 "prepaid": "online payment (link bheja jayega)", "rto": "order wapas bhejna"},
"hi": {
 "start": "नमस्ते, आपके {brand} ऑर्डर के लिए Dellivery से। डिलीवरी नहीं हो पाई।",
 "CUSTOMER_NOT_REACHABLE": "दोबारा किस दिन और किस समय आएँ? (सुबह, दोपहर या शाम)",
 "FUTURE_DELIVERY_REQUESTED": "आपको किस दिन और समय चाहिए? (सुबह, दोपहर या शाम)",
 "ADDRESS_ISSUE": "अपना पूरा पता, लैंडमार्क और पिनकोड भेजिए।",
 "COD_NOT_READY": "नया डिलीवरी समय चाहिए, या ऑनलाइन भुगतान करेंगे?",
 "CUSTOMER_REFUSED": "क्या आपको यह ऑर्डर चाहिए?",
 "ask_day": "किस दिन? आज से 3 दिन तक, रविवार नहीं।",
 "ask_slot": "किस समय: सुबह, दोपहर या शाम?",
 "ask_address": "घर नंबर, गली, लैंडमार्क और पिनकोड भेजिए।",
 "bad_pincode": "इस पिनकोड पर डिलीवरी नहीं हो सकती। सही 6 अंकों का पिनकोड भेजिए।",
 "confirm": "पुष्टि कीजिए: {summary}। YES या NO लिखिए।",
 "done": "हो गया। आपका अनुरोध सेव हो गया। धन्यवाद।",
 "team": "हमारी टीम जाँच करके आपसे संपर्क करेगी।",
 "no_promise": "माफ़ कीजिए, हम छूट, रिफंड या मुफ़्त डिलीवरी नहीं दे सकते।",
 "redirect": "मैं सिर्फ़ इस डिलीवरी में मदद कर सकता हूँ।",
 "close": "परेशानी के लिए माफ़ी। हमारी टीम आपकी मदद करेगी।",
 "stopped": "अब आपको हमारे संदेश नहीं आएँगे।",
 "reminder": "याद दिलाना: आपका ऑर्डर रुका है। कृपया जवाब दीजिए।",
 "reattempt": "{date} को डिलीवरी, {slot}", "address_update": "नया पता {line1}, {pincode}",
 "prepaid": "ऑनलाइन भुगतान (लिंक भेजा जाएगा)", "rto": "ऑर्डर वापस भेजना"},
"ta": {
 "start": "வணக்கம், உங்கள் {brand} ஆர்டர் பற்றி Dellivery. டெலிவரி செய்ய முடியவில்லை.",
 "CUSTOMER_NOT_REACHABLE": "மீண்டும் எந்த நாள், எந்த நேரம் வரலாம்? (காலை, மதியம், மாலை)",
 "FUTURE_DELIVERY_REQUESTED": "எந்த நாள், எந்த நேரம் வேண்டும்? (காலை, மதியம், மாலை)",
 "ADDRESS_ISSUE": "முழு முகவரி, அடையாள இடம், பின்கோடு அனுப்புங்கள்.",
 "COD_NOT_READY": "வேறு நேரம் வேண்டுமா, அல்லது ஆன்லைனில் செலுத்துகிறீர்களா?",
 "CUSTOMER_REFUSED": "இந்த ஆர்டர் உங்களுக்கு வேண்டுமா?",
 "ask_day": "எந்த நாள்? இன்று முதல் 3 நாட்களுக்குள், ஞாயிறு இல்லை.",
 "ask_slot": "எந்த நேரம்: காலை, மதியம் அல்லது மாலை?",
 "ask_address": "வீட்டு எண், தெரு, அடையாள இடம், பின்கோடு அனுப்புங்கள்.",
 "bad_pincode": "இந்த பின்கோடை பயன்படுத்த முடியாது. சரியான 6 இலக்க பின்கோடு அனுப்புங்கள்.",
 "confirm": "உறுதி செய்யுங்கள்: {summary}. YES அல்லது NO.",
 "done": "முடிந்தது. உங்கள் கோரிக்கை சேமிக்கப்பட்டது. நன்றி.",
 "team": "எங்கள் குழு சரிபார்த்து உங்களைத் தொடர்பு கொள்ளும்.",
 "no_promise": "மன்னிக்கவும், தள்ளுபடி, பணத்தைத் திருப்புதல், இலவச டெலிவரி தர முடியாது.",
 "redirect": "இந்த டெலிவரிக்கு மட்டுமே உதவ முடியும்.",
 "close": "சிரமத்திற்கு வருந்துகிறோம். எங்கள் குழு உதவும்.",
 "stopped": "இனி எங்களிடமிருந்து செய்திகள் வராது.",
 "reminder": "நினைவூட்டல்: உங்கள் ஆர்டர் காத்திருக்கிறது. பதிலளிக்கவும்.",
 "reattempt": "{date} அன்று டெலிவரி, {slot}", "address_update": "புதிய முகவரி {line1}, {pincode}",
 "prepaid": "ஆன்லைன் கட்டணம் (இணைப்பு அனுப்பப்படும்)", "rto": "ஆர்டரைத் திருப்பி அனுப்புதல்"},
}

HINGLISH = r"\b(hai|haan|nahi|karo|kal|parso|aaj|chahiye|bhej|subah|shaam|dopahar|kya|mein|toh|lunga)\b"


def detect_language(text, current):
    if re.search(r"[\u0B80-\u0BFF]", text):
        return "ta"
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    if re.search(HINGLISH, text.lower()):
        return "hinglish"
    if len(re.findall(r"[a-zA-Z]+", text)) >= 3:
        return "en"
    return current   # "yes" or "STOP" do not tell us the language


def say(state, key, **values):
    return TEXT[state["language"]][key].format(**values)

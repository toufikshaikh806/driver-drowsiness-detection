import requests

# Your configuration
TEXTMEBOT_API_KEY = "6rqWrG5MDELC"
# We'll try the last used number
RECIPIENT_NUMBER = "9921292686" 

def test_textmebot(number):
    print(f"\n--- Testing TextMeBot with number: {number} ---")
    
    # TextMeBot often requires international format (e.g. 91 for India)
    # If the user enters 9921292686, we might need 919921292686
    
    message = "Test message from Drowsiness Detection System via TextMeBot"
    encoded_text = requests.utils.quote(message)
    
    url = f"https://api.textmebot.com/send.php?recipient={number}&apikey={TEXTMEBOT_API_KEY}&text={encoded_text}"
    
    try:
        print(f"Sending request to: {url}")
        response = requests.get(url, timeout=15)
        
        print(f"Status Code: {response.status_code}")
        print(f"Response Body: {response.text}")
        
        if response.status_code == 200:
            if "SUCCESS" in response.text.upper() or "SENT" in response.text.upper():
                print("✅ Success! The API accepted the message.")
            else:
                print("⚠️ API returned 200 but body might indicate an issue.")
        else:
            print(f"❌ Failed with status {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    # Test 1: Raw number
    test_textmebot(RECIPIENT_NUMBER)
    
    # Test 2: With 91 prefix (India) as a common requirement
    test_textmebot("91" + RECIPIENT_NUMBER)


import os
import requests
from dotenv import load_dotenv

load_dotenv()



def search_restaurants(query: str, location: str):
    """Search real restaurants using Google Places."""

    api_key = os.getenv("GOOGLE_PLACES_API_KEY")

    if not api_key:
        return {
            "error": "Google Places API key is missing."
        }

    url = (
        "https://places.googleapis.com/v1/places:searchText"
    )

    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": (
            "places.displayName,"
            "places.formattedAddress,"
            "places.googleMapsUri,"
            "places.websiteUri"
        )
    }

    payload = {
        "textQuery": f"{query} restaurants in {location}",
        "maxResultCount": 5
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=20
    )

    response.raise_for_status()

    data = response.json()

    restaurants = []

    for place in data.get("places", []):
        restaurants.append({
            "name": place.get(
                "displayName", {}
            ).get("text"),
            "address": place.get("formattedAddress"),
            "maps": place.get("googleMapsUri"),
            "website": place.get("websiteUri")
        })

    return restaurants

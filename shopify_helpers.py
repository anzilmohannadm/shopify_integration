import httpx
import json
import logging
import re
from typing import Optional, List, Dict, TypedDict

# Configure logging
# logging.basicConfig(level=logging.INFO)

SHOPIFY_SHOP_URL = "bywho-drips.myshopify.com"
SHOPIFY_API_PASSWORD = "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"

# Type Definitions
class ShopifyProductVariant(TypedDict):
    """Represents a product variant in Shopify."""
    id: str
    title: str
    price: str

class ShopifyProduct(TypedDict):
    """Represents a Shopify product."""
    id: str
    title: str
    status: str
    variants: List[ShopifyProductVariant]

class ShopifyLineItem(TypedDict):
    """Represents a line item for a Shopify order."""
    variant_id: str
    quantity: int

class ShopifyOrder(TypedDict):
    """Represents a Shopify order structure."""
    email: str
    line_items: List[ShopifyLineItem]
    financial_status: Optional[str] # "paid" or "pending"

class ShopifySearchResult(TypedDict):
    """Represents a single product found in a search result."""
    variant_id: str
    title: str
    price: str
    status: str

# --- Helper Functions ---
async def call_shopify_api(
    shop_url: str,
    api_password: str,
    endpoint: str,
    method: str = "GET",
    params: Optional[Dict] = None,
    json_data: Optional[Dict] = None
) -> Dict:
    """
    Generic asynchronous function to make HTTP requests to the Shopify Admin API.
    Handles authentication and basic error checking.
    """
    url = f"https://{SHOPIFY_SHOP_URL}/admin/api/2024-07/{endpoint}" 
    headers = {
        "X-Shopify-Access-Token": SHOPIFY_API_PASSWORD,
        "Content-Type": "application/json"
    }

    try:
        async with httpx.AsyncClient() as client:
            if method == "GET":
                response = await client.get(url, headers=headers, params=params, timeout=30)
            elif method == "POST":
                response = await client.post(url, headers=headers, params=params, json=json_data, timeout=30)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

        response.raise_for_status()
        return response.json()

    except httpx.HTTPStatusError as e:
        logging.error(f"Shopify API HTTP error for {url}: {e.response.status_code} - {e.response.text}")
        return {"error": f"Shopify API error: {e.response.status_code} - {e.response.text}"}
    except httpx.RequestError as e:
        logging.error(f"Shopify API request error for {url}: {e}")
        return {"error": f"Shopify API request failed: {e}"}
    except Exception as e:
        logging.error(f"Unexpected error calling Shopify API for {url}: {e}")
        return {"error": f"An unexpected error occurred: {e}"}


async def get_products_from_shopify(
    shop_url: str,
    api_password: str,
    query: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 5,
    page_info: Optional[str] = None
) -> Dict:
    """
    Fetches products from Shopify by title, product_type (category), or tags..
    """
    params = {"limit": limit}
    if page_info:
        params["page_info"] = page_info

    response_data = await call_shopify_api(
        shop_url=shop_url,
        api_password=api_password,
        endpoint="products.json",
        method="GET",
        params=params
    )

    if "error" in response_data:
        return response_data

    products_raw: List[Dict] = response_data.get("products", [])
    filtered_products_raw = products_raw

    if query:
        filtered_products_raw = [
            p for p in filtered_products_raw 
            if query.lower() in p.get("title", "").lower()
        ]
    if category:
        filtered_products_raw = [
            p for p in filtered_products_raw 
            if category.lower() in p.get("product_type", "").lower()
               or category.lower() in " ".join(p.get("tags", [])).lower()
        ]

    result_products: List[ShopifySearchResult] = []
    for p in filtered_products_raw:
        first_variant = p.get("variants", [{}])[0]
        result_products.append({
            "variant_id": str(first_variant.get("id")), 
            "title": p.get("title", "N/A"),
            "price": first_variant.get("price", "N/A"),
            "status": p.get("status", "N/A")
        })

    return {"products": result_products}


async def create_order_in_shopify(
    shop_url: str,
    api_password: str,
    order_details: ShopifyOrder
) -> Dict:
    """
    Creates a new order in Shopify.
    """
    json_payload = {
        "order": {
            "email": order_details["email"],
            "fulfillment_status": None, 
            "financial_status": order_details.get("financial_status", "pending"), 
            "line_items": [
                {"variant_id": item["variant_id"], "quantity": item["quantity"]}
                for item in order_details["line_items"]
            ]
        }
    }

    response_data = await call_shopify_api(
        shop_url=shop_url,
        api_password=api_password,
        endpoint="orders.json",
        method="POST",
        json_data=json_payload
    )

    if "error" in response_data:
        return response_data

    return response_data.get("order", {})

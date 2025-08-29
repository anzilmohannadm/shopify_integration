import logging
import traceback
from typing import List, Dict, Optional
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from app.agents.helpers.shopify_helpers import (
    ShopifyProduct,
    ShopifyLineItem,
    ShopifyOrder,
    ShopifySearchResult,
    get_products_from_shopify,
    create_order_in_shopify
)

# Configure logging
logging.basicConfig(level=logging.INFO)

@tool
async def search_shopify_products(
    config: RunnableConfig,
    query: str,
    category: Optional[str] = None,
    limit: int = 5,
    page_info: Optional[str] = None
) -> Dict:
    """
    Searches for Shopify products by title and category and shows their details and price.
    Supports pagination using page_info.

    Args:
        query (Optional[str]): The search term for product titles. If None, returns recent products.
        limit (int): The maximum number of products to return. Defaults to 5.
        page_info (Optional[str]): A pagination token to retrieve the next set of results.
                                   Obtained from the 'next_page_info' field of a previous search result.

    Returns:
        Dict: A dictionary containing:
              - "products" (List[ShopifySearchResult]): A list of matching products with variant_id, title, price, and status.
              - "next_page_info" (Optional[str]): A token for the next page of results, or None if no more pages.
              - "error" (Optional[str]): An error message if the operation failed.
    """

    try:
        shopify_config = config.get("configurable", {})
        shop_url = shopify_config.get("shopify_shop_url")
        api_password = shopify_config.get("shopify_api_password")

        if not shop_url or not api_password:
            return {"error": "Shopify API credentials (shop_url, api_password) not found in config."}

        result = await get_products_from_shopify(
            shop_url=shop_url,
            api_password=api_password,
            query=query,
            category=category,
            limit=limit,
            page_info=page_info
        )
        return result

    except Exception as e:
        logging.error(f"Error in search_shopify_products: {e}")
        logging.info(traceback.print_exc())
        return {"error": f"An unexpected error occurred during product search: {e}"}

@tool
async def create_shopify_order(
    config: RunnableConfig,
    email: str,
    line_items: List[ShopifyLineItem],
    financial_status: Optional[str] = "pending" 
) -> Dict:
    """
    Creates a new Shopify order.

    Args:
        email (str): The customer's email address for the order.
        line_items (List[ShopifyLineItem]): A list of dictionaries, each with "variant_id" (str) and "quantity" (int).
                                            Example: [{"variant_id": "1234567890", "quantity": 1}]
        financial_status (Optional[str]): The financial status of the order ("paid" or "pending"). Defaults to "pending".

    Returns:
        Dict: A dictionary representing the created order details from Shopify, or an error message.
              Example success: {"id": "order_id", "email": "customer@example.com", ...}
              Example error: {"error": "Error message"}
    """
    try:
        shopify_config = config.get("configurable", {})
        shop_url = shopify_config.get("shopify_shop_url")
        api_password = shopify_config.get("shopify_api_password")

        if not shop_url or not api_password:
            return {"error": "Shopify API credentials (shop_url, api_password) not found in config."}

        order_details: ShopifyOrder = {
            "email": email,
            "line_items": line_items,
            "financial_status": financial_status
        }

        result = await create_order_in_shopify(
            shop_url=shop_url,
            api_password=api_password,
            order_details=order_details
        )
        return result

    except Exception as e:
        logging.error(f"Error in create_shopify_order: {e}")
        logging.info(traceback.print_exc())
        return {"error": f"An unexpected error occurred during order creation: {e}"}

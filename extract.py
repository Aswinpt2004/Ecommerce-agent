import google.generativeai as genai
from PIL import Image
import os
from dotenv import load_dotenv

# Get the directory of the current script
current_dir = os.path.dirname(os.path.abspath(__file__))
# Construct the path to the .env file
dotenv_path = os.path.join(current_dir, '.env')
# Load the .env file
load_dotenv(dotenv_path=dotenv_path)

from pydantic import BaseModel, Field
from typing import List, Optional

class ProductDetail(BaseModel):
    name: str = Field(description="The name of the product.")
    brand: Optional[str] = Field(description="The brand or manufacturer of the product. Search and identify this carefully.")
    category: Optional[str] = Field(description="The category of the product (e.g., Electronics, Fashion, Home Decor, Grocery).")
    price: Optional[float] = Field(description="The price of the product if visible.")
    currency: Optional[str] = Field(description="The currency of the price (e.g.INR).")
    description: str = Field(description="A concise description of the product, including key features, design, and colors.")
    slug: str = Field(description="A unique, URL-safe, SEO-friendly slug for the product in lowercase, e.g., 'keychron-k2-keyboard'.")
    tags: List[str] = Field(description="Relevant tags or keywords for categorizing this product.")
    key_features: List[str] = Field(description="Bullet points of key features or specifications.")

class CatalogExtraction(BaseModel):
    title: str = Field(description="A suitable general title for the catalog or the item extracted.")
    products: List[ProductDetail] = Field(description="List of products identified and extracted from the image.")
    summary: str = Field(description="An overall summary of the contents in the image.")

genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

model = genai.GenerativeModel("gemini-2.5-flash")


def extract_products(image_path):
    image = Image.open(image_path)

    prompt = (
    "You are an AI Product Catalog Extraction Agent.\n\n"

    "Analyze the uploaded image carefully and identify every unique product visible. "
    "The image may contain one or multiple products.\n\n"

    "For each product extract:\n"
    "- Exact product name.\n"
    "- Brand or manufacturer (identify carefully; infer only if highly confident).\n"
    "- Appropriate product category.\n"
    "- A detailed description including design, appearance, color, material, purpose and important characteristics.\n"
    "- At least 5 relevant key features whenever possible.\n"
    "- Relevant searchable tags.\n"
    "- A unique lowercase SEO-friendly slug using the format brand-product-name.\n\n"

    "Pricing Rules:\n"
    "1. If the price is clearly visible in the image, extract it.\n"
    "2. If the price is NOT visible but the exact product can be confidently identified, estimate the current Indian market price.\n"
    "3. Always return the currency as 'INR'.\n"
    "4. If an accurate price cannot be estimated confidently, set the price to null.\n\n"

    "Catalog Rules:\n"
    "1. Detect multiple products if present.\n"
    "2. Remove duplicate products.\n"
    "3. Do not create products that are not visible.\n"
    "4. Generate a meaningful title for the entire catalog.\n"
    "5. Generate an overall summary describing the complete image.\n"
    "6. If any field cannot be determined confidently, return null instead of guessing.\n"
    "7. Return ONLY valid JSON that matches the provided schema."
)

    response = model.generate_content(
        contents=[prompt, image],
        generation_config=genai.GenerationConfig(
            response_mime_type="application/json",
            response_schema=CatalogExtraction
        )
    )

    return response.text

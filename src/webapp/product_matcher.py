"""Utility module for matching skin tone hex codes to concealer products."""
import json
import os
from typing import Dict, Optional
from urllib.parse import urlparse, urlencode, parse_qs, urlunparse

from colormath.color_conversions import convert_color
from colormath.color_diff import delta_e_cie2000
from colormath.color_objects import sRGBColor, LabColor


# Path to the concealer products JSON file
# This matches the PROJECT_ROOT calculation in app.py
_current_dir = os.path.dirname(os.path.abspath(__file__))
# From src/webapp/, go up two levels to project root
PROJECT_ROOT = os.path.abspath(os.path.join(_current_dir, "..", ".."))
PRODUCTS_JSON_PATH = os.path.join(PROJECT_ROOT, "concealer_products_hex copy.json")


class ProductMatcher:
    """Matches skin tone hex codes to concealer products."""
    
    def __init__(self, json_path: Optional[str] = None):
        """Initialize the matcher with products from JSON file."""
        self.json_path = json_path or PRODUCTS_JSON_PATH
        self.products = []
        self.shades_map = []  # List of (hex, product_idx, shade_idx) tuples
        self._load_products()
    
    def _load_products(self):
        """Load products from JSON file and build shade lookup."""
        if not os.path.exists(self.json_path):
            raise FileNotFoundError(f"Products JSON file not found: {self.json_path}")
        
        with open(self.json_path, 'r', encoding='utf-8') as f:
            self.products = json.load(f)
        
        # Build a flat list of all shades with their hex codes
        self.shades_map = []
        for product_idx, product in enumerate(self.products):
            for shade_idx, shade in enumerate(product.get("shades", [])):
                hex_code = shade.get("swatchDominantHex")
                if hex_code:
                    self.shades_map.append((hex_code, product_idx, shade_idx))
    
    def _hex_to_lab(self, hex_code: str) -> LabColor:
        """Convert hex color to LAB color space for distance calculation."""
        # Remove # if present and convert to RGB
        hex_code = hex_code.lstrip('#').upper()
        if len(hex_code) == 6:
            r = int(hex_code[0:2], 16)
            g = int(hex_code[2:4], 16)
            b = int(hex_code[4:6], 16)
            rgb = sRGBColor(rgb_r=r, rgb_g=g, rgb_b=b, is_upscaled=True)
            return convert_color(rgb, LabColor)
        else:
            raise ValueError(f"Invalid hex code: {hex_code}")
    
    def _build_url_with_sku(self, base_url: str, sku_id: str) -> str:
        """Build a product URL with the specific SKU ID."""
        if not base_url:
            return ""
        
        # Parse the existing URL
        parsed = urlparse(base_url)
        query_params = parse_qs(parsed.query)
        
        # Update or add the skuId parameter
        query_params['skuId'] = [sku_id]
        
        # Reconstruct the URL
        new_query = urlencode(query_params, doseq=True)
        new_parsed = parsed._replace(query=new_query)
        return urlunparse(new_parsed)
    
    def _build_product_info(self, product_idx: int, shade_idx: int, matched_hex: str, distance: float) -> Dict:
        """Build product info dictionary for a matched shade."""
        product = self.products[product_idx]
        shade = product["shades"][shade_idx]
        
        shade_sku_id = shade.get("skuId", "")
        base_url = product.get("url", "")
        
        url_with_sku = self._build_url_with_sku(base_url, shade_sku_id) if shade_sku_id and base_url else base_url
        
        # Construct shade-specific product image URL using SKU ID
        shade_image = ""
        if shade_sku_id:
            shade_image = f"https://www.sephora.com/productimages/sku/s{shade_sku_id}-main-zoom.jpg?imwidth=270"
        else:
            # Fallback to product-level image if no SKU ID
            shade_image = product.get("image", "")
        
        return {
            "productName": product.get("productName"),
            "brandName": product.get("brandName"),
            "price": product.get("price"),
            "url": url_with_sku,
            "shadeName": shade.get("name"),
            "skuId": shade_sku_id,
            "matchedHex": matched_hex,
            "distance": round(distance, 2),
            "image": shade_image,
        }
    
    def find_closest_match(self, target_hex: str, include_lighter: bool = True) -> Optional[Dict]:
        """
        Find the closest matching concealer shade for the given hex code.
        Also finds a lighter shade recommendation for concealer use.
        
        Args:
            target_hex: Target hex color code (e.g., "#E4C090")
            include_lighter: Whether to also find a lighter shade recommendation
            
        Returns:
            Dictionary with product info, matching shade, and optionally a lighter shade, or None if no products found
        """
        if not self.shades_map:
            return None
        
        target_hex = target_hex.upper().lstrip('#')
        if len(target_hex) == 6:
            target_hex = '#' + target_hex
        else:
            target_hex = '#' + target_hex if not target_hex.startswith('#') else target_hex
        
        try:
            target_lab = self._hex_to_lab(target_hex)
        except (ValueError, Exception):
            return None
        
        # Calculate distance to all shades
        min_distance = float('inf')
        best_match = None
        
        for shade_hex, product_idx, shade_idx in self.shades_map:
            try:
                shade_lab = self._hex_to_lab(shade_hex)
                distance = delta_e_cie2000(target_lab, shade_lab)
                
                if distance < min_distance:
                    min_distance = distance
                    best_match = (product_idx, shade_idx, shade_hex, shade_lab)
            except (ValueError, Exception):
                continue
        
        if best_match is None:
            return None
        
        product_idx, shade_idx, matched_hex, matched_lab = best_match
        result = self._build_product_info(product_idx, shade_idx, matched_hex, min_distance)
        
        # Find a lighter shade recommendation
        if include_lighter:
            lighter_match = self._find_lighter_shade(target_lab, matched_lab, product_idx, shade_idx)
            if lighter_match:
                result["lighterShade"] = lighter_match
            # Also find a darker shade recommendation
            darker_match = self._find_darker_shade(target_lab, matched_lab, product_idx, shade_idx)
            if darker_match:
                result["darkerShade"] = darker_match
        
        return result
    
    def _find_lighter_shade(self, target_lab: LabColor, matched_lab: LabColor, matched_product_idx: int, matched_shade_idx: int) -> Optional[Dict]:
        """
        Find a lighter shade than the matched shade, preferably from the same product.
        
        Args:
            target_lab: Original skin tone in LAB color space
            matched_lab: Matched shade in LAB color space
            matched_product_idx: Index of the product with the matched shade
            matched_shade_idx: Index of the matched shade
            
        Returns:
            Dictionary with lighter shade info, or None if no lighter shade found
        """
        matched_l_value = matched_lab.lab_l
        target_l_value = target_lab.lab_l
        
        # First, try to find a lighter shade in the same product
        matched_product = self.products[matched_product_idx]
        lighter_in_same_product = None
        min_distance_same_product = float('inf')
        
        for shade_idx, shade in enumerate(matched_product.get("shades", [])):
            shade_hex = shade.get("swatchDominantHex")
            if not shade_hex:
                continue
            
            try:
                shade_lab = self._hex_to_lab(shade_hex)
                shade_l_value = shade_lab.lab_l
                
                # Check if this shade is lighter than the matched shade and the target
                # For concealer, we want it lighter than both the match and the original skin tone
                if shade_l_value > matched_l_value and shade_l_value > target_l_value:
                    # Calculate distance to the matched shade to find the closest lighter one
                    distance = delta_e_cie2000(shade_lab, matched_lab)
                    if distance < min_distance_same_product:
                        min_distance_same_product = distance
                        lighter_in_same_product = (matched_product_idx, shade_idx, shade_hex)
            except (ValueError, Exception):
                continue
        
        # If we found a lighter shade in the same product, use it
        if lighter_in_same_product:
            product_idx, shade_idx, shade_hex = lighter_in_same_product
            try:
                shade_lab = self._hex_to_lab(shade_hex)
                distance = delta_e_cie2000(target_lab, shade_lab)
                return self._build_product_info(product_idx, shade_idx, shade_hex, distance)
            except (ValueError, Exception):
                pass
        
        # Otherwise, search all products for the closest lighter shade
        min_distance_all = float('inf')
        lighter_match_all = None
        
        for shade_hex, product_idx, shade_idx in self.shades_map:
            # Skip the matched shade itself
            if product_idx == matched_product_idx and shade_idx == matched_shade_idx:
                continue
            
            try:
                shade_lab = self._hex_to_lab(shade_hex)
                shade_l_value = shade_lab.lab_l
                
                # Find shades that are lighter than both the match and target
                if shade_l_value > matched_l_value and shade_l_value > target_l_value:
                    # Prefer shades that are close to the matched shade but lighter
                    distance_to_match = delta_e_cie2000(shade_lab, matched_lab)
                    distance_to_target = delta_e_cie2000(shade_lab, target_lab)
                    
                    # Combined score: prefer closer to match but also reasonable distance to target
                    # Weight: 70% distance to match, 30% distance to target
                    combined_distance = 0.7 * distance_to_match + 0.3 * distance_to_target
                    
                    if combined_distance < min_distance_all:
                        min_distance_all = combined_distance
                        lighter_match_all = (product_idx, shade_idx, shade_hex, distance_to_target)
            except (ValueError, Exception):
                continue
        
        if lighter_match_all:
            product_idx, shade_idx, shade_hex, distance = lighter_match_all
            return self._build_product_info(product_idx, shade_idx, shade_hex, distance)
        
        return None

    def _find_darker_shade(self, target_lab: LabColor, matched_lab: LabColor, matched_product_idx: int, matched_shade_idx: int) -> Optional[Dict]:
        """
        Find a darker shade than the matched shade, preferably from the same product.
        """
        matched_l_value = matched_lab.lab_l
        target_l_value = target_lab.lab_l

        # Try same product first
        matched_product = self.products[matched_product_idx]
        darker_in_same_product = None
        min_distance_same_product = float('inf')

        for shade_idx, shade in enumerate(matched_product.get("shades", [])):
            shade_hex = shade.get("swatchDominantHex")
            if not shade_hex:
                continue
            try:
                shade_lab = self._hex_to_lab(shade_hex)
                shade_l_value = shade_lab.lab_l
                # Darker than both the match and target
                if shade_l_value < matched_l_value and shade_l_value < target_l_value:
                    distance = delta_e_cie2000(shade_lab, matched_lab)
                    if distance < min_distance_same_product:
                        min_distance_same_product = distance
                        darker_in_same_product = (matched_product_idx, shade_idx, shade_hex)
            except (ValueError, Exception):
                continue

        if darker_in_same_product:
            product_idx, shade_idx, shade_hex = darker_in_same_product
            try:
                shade_lab = self._hex_to_lab(shade_hex)
                distance = delta_e_cie2000(target_lab, shade_lab)
                return self._build_product_info(product_idx, shade_idx, shade_hex, distance)
            except (ValueError, Exception):
                pass

        # Search all products
        min_distance_all = float('inf')
        darker_match_all = None

        for shade_hex, product_idx, shade_idx in self.shades_map:
            if product_idx == matched_product_idx and shade_idx == matched_shade_idx:
                continue
            try:
                shade_lab = self._hex_to_lab(shade_hex)
                shade_l_value = shade_lab.lab_l
                if shade_l_value < matched_l_value and shade_l_value < target_l_value:
                    distance_to_match = delta_e_cie2000(shade_lab, matched_lab)
                    distance_to_target = delta_e_cie2000(shade_lab, target_lab)
                    combined_distance = 0.7 * distance_to_match + 0.3 * distance_to_target
                    if combined_distance < min_distance_all:
                        min_distance_all = combined_distance
                        darker_match_all = (product_idx, shade_idx, shade_hex, distance_to_target)
            except (ValueError, Exception):
                continue

        if darker_match_all:
            product_idx, shade_idx, shade_hex, distance = darker_match_all
            return self._build_product_info(product_idx, shade_idx, shade_hex, distance)

        return None


# Global instance (lazy-loaded)
_matcher_instance: Optional[ProductMatcher] = None


def get_matcher() -> ProductMatcher:
    """Get or create the global ProductMatcher instance."""
    global _matcher_instance
    if _matcher_instance is None:
        _matcher_instance = ProductMatcher()
    return _matcher_instance


def find_product_match(hex_code: str) -> Optional[Dict]:
    """
    Convenience function to find product match for a hex code.
    
    Args:
        hex_code: Skin tone hex code
        
    Returns:
        Product match dictionary or None
    """
    matcher = get_matcher()
    return matcher.find_closest_match(hex_code)


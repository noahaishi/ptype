#!/usr/bin/env python3
"""
Test script to verify market cap vs price distinction fix
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from server import try_market_query, _extract_symbol_from_text

def test_market_cap_vs_price():
    """Test that market cap and price queries are handled correctly"""
    
    print("Testing Market Cap vs Price Distinction")
    print("=" * 50)
    
    # Test cases
    test_cases = [
        # Price queries
        ("whats bitcoin price", "Should return price data"),
        ("ethereum price", "Should return price data"),
        ("solana current price", "Should return price data"),
        ("doge last price", "Should return price data"),
        
        # Market cap queries
        ("whats bitcoin market cap", "Should return market cap data"),
        ("ethereum mkt cap", "Should return market cap data"),
        ("solana marketcap", "Should return market cap data"),
        ("doge cap", "Should return market cap data"),
        
        # Mixed queries
        ("bitcoin price and market cap", "Should return both"),
        ("ethereum mkt cap and price", "Should return both"),
    ]
    
    print("\nTesting Market Query Function:")
    print("-" * 40)
    
    for test_message, expected in test_cases:
        print(f"\nTesting: '{test_message}'")
        print(f"Expected: {expected}")
        
        # Test symbol extraction
        symbol = _extract_symbol_from_text(test_message)
        print(f"Extracted symbol: {symbol}")
        
        # Test market query
        result = try_market_query(test_message)
        if result:
            print(f"Result: {result}")
            
            # Check if result contains appropriate data
            if "market cap" in test_message.lower() or "mkt cap" in test_message.lower() or "marketcap" in test_message.lower():
                if "Market Cap:" in result:
                    print("✅ Correctly returned market cap data")
                else:
                    print("❌ Failed to return market cap data")
            elif "price" in test_message.lower():
                if "$" in result and "Market Cap:" not in result:
                    print("✅ Correctly returned price data only")
                else:
                    print("❌ May have returned wrong data type")
        else:
            print("No result (falls back to AI)")
    
    print("\n" + "=" * 50)
    print("Test completed!")

if __name__ == "__main__":
    test_market_cap_vs_price()

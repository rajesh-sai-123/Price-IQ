"""
Simple Price Prediction Script
Use this to quickly predict optimal prices for products
"""

import pickle
import pandas as pd
import numpy as np

def predict_optimal_price(
    base_price,
    competitor_price,
    stock_level,
    customer_reviews,
    average_rating,
    category='Electronics'
):
    """
    Predict optimal price for a product
    
    Parameters:
    -----------
    base_price : float
        Your product's base/cost price
    competitor_price : float
        Competitor's price for similar product
    stock_level : int
        Current stock/inventory level
    customer_reviews : int
        Number of customer reviews
    average_rating : float
        Average customer rating (1-5)
    category : str
        Product category: 'Electronics', 'Clothing', 'Home', or 'Toys'
    
    Returns:
    --------
    dict : Prediction results and recommendations
    """
    
    # Load the trained model and scaler
    try:
        with open('rf_model.pkl', 'rb') as f:
            model = pickle.load(f)
        with open('scaler.pkl', 'rb') as f:
            scaler = pickle.load(f)
    except FileNotFoundError:
        return {
            'error': 'Model files not found. Please train the model first.'
        }
    
    # Prepare features
    features = pd.DataFrame([{
        'Base Price': base_price,
        'Competitor Price': competitor_price,
        'Stock Level': stock_level,
        'Customer Reviews': customer_reviews,
        'Average Rating': average_rating,
    }])
    
    # Add category one-hot encoding
    for cat in ['Clothing', 'Electronics', 'Home', 'Toys']:
        features[f'Category_{cat}'] = 1 if category == cat else 0
    
    # Scale features
    features_scaled = scaler.transform(features)
    
    # Make prediction
    predicted_price = model.predict(features_scaled)[0]
    
    # Calculate insights
    price_diff = predicted_price - base_price
    percent_diff = (price_diff / base_price) * 100
    
    # Determine pricing status
    if abs(percent_diff) < 5:
        status = 'OPTIMAL'
        recommendation = 'Current pricing is optimal. Maintain this price point.'
    elif price_diff > 0:
        status = 'UNDERPRICED'
        recommendation = f'Consider increasing price by ${abs(price_diff):.2f} ({abs(percent_diff):.1f}%) to maximize revenue.'
    else:
        status = 'OVERPRICED'
        recommendation = f'Consider decreasing price by ${abs(price_diff):.2f} ({abs(percent_diff):.1f}%) to improve competitiveness.'
    
    return {
        'predicted_price': round(predicted_price, 2),
        'current_price': base_price,
        'competitor_price': competitor_price,
        'price_difference': round(price_diff, 2),
        'percent_difference': round(percent_diff, 2),
        'status': status,
        'recommendation': recommendation
    }


# ============================================================================
# EXAMPLE USAGE
# ============================================================================
if __name__ == '__main__':
    print("=" * 70)
    print("PRODUCT PRICE OPTIMIZATION - PREDICTION TOOL")
    print("=" * 70)
    
    # Example 1: Electronics Product
    print("\n📱 Example 1: Electronics Product")
    print("-" * 70)
    
    result1 = predict_optimal_price(
        base_price=299.99,
        competitor_price=289.99,
        stock_level=150,
        customer_reviews=245,
        average_rating=4.3,
        category='Electronics'
    )
    
    if 'error' not in result1:
        print(f"Current Price:      ${result1['current_price']:.2f}")
        print(f"Competitor Price:   ${result1['competitor_price']:.2f}")
        print(f"Predicted Price:    ${result1['predicted_price']:.2f}")
        print(f"Price Difference:   ${result1['price_difference']:.2f} ({result1['percent_difference']:.1f}%)")
        print(f"Status:             {result1['status']}")
        print(f"Recommendation:     {result1['recommendation']}")
    else:
        print(result1['error'])
    
    # Example 2: Clothing Product
    print("\n👕 Example 2: Clothing Product")
    print("-" * 70)
    
    result2 = predict_optimal_price(
        base_price=49.99,
        competitor_price=54.99,
        stock_level=500,
        customer_reviews=89,
        average_rating=3.8,
        category='Clothing'
    )
    
    if 'error' not in result2:
        print(f"Current Price:      ${result2['current_price']:.2f}")
        print(f"Competitor Price:   ${result2['competitor_price']:.2f}")
        print(f"Predicted Price:    ${result2['predicted_price']:.2f}")
        print(f"Price Difference:   ${result2['price_difference']:.2f} ({result2['percent_difference']:.1f}%)")
        print(f"Status:             {result2['status']}")
        print(f"Recommendation:     {result2['recommendation']}")
    
    # Example 3: Home Product
    print("\n🏠 Example 3: Home Product")
    print("-" * 70)
    
    result3 = predict_optimal_price(
        base_price=129.99,
        competitor_price=139.99,
        stock_level=75,
        customer_reviews=156,
        average_rating=4.6,
        category='Home'
    )
    
    if 'error' not in result3:
        print(f"Current Price:      ${result3['current_price']:.2f}")
        print(f"Competitor Price:   ${result3['competitor_price']:.2f}")
        print(f"Predicted Price:    ${result3['predicted_price']:.2f}")
        print(f"Price Difference:   ${result3['price_difference']:.2f} ({result3['percent_difference']:.1f}%)")
        print(f"Status:             {result3['status']}")
        print(f"Recommendation:     {result3['recommendation']}")
    
    print("\n" + "=" * 70)
    print("✓ Predictions Complete!")
    print("=" * 70)
    
    # Interactive mode
    print("\n🔍 Want to predict a custom product? (y/n): ", end="")
    choice = input().strip().lower()
    
    if choice == 'y':
        print("\nEnter product details:")
        try:
            base_price = float(input("Base Price: $"))
            competitor_price = float(input("Competitor Price: $"))
            stock_level = int(input("Stock Level: "))
            customer_reviews = int(input("Customer Reviews: "))
            average_rating = float(input("Average Rating (1-5): "))
            print("Category options: Electronics, Clothing, Home, Toys")
            category = input("Category: ").strip()
            
            result = predict_optimal_price(
                base_price, competitor_price, stock_level,
                customer_reviews, average_rating, category
            )
            
            print("\n" + "=" * 70)
            print("PREDICTION RESULTS")
            print("=" * 70)
            print(f"Current Price:      ${result['current_price']:.2f}")
            print(f"Competitor Price:   ${result['competitor_price']:.2f}")
            print(f"Predicted Price:    ${result['predicted_price']:.2f}")
            print(f"Price Difference:   ${result['price_difference']:.2f} ({result['percent_difference']:.1f}%)")
            print(f"Status:             {result['status']}")
            print(f"Recommendation:     {result['recommendation']}")
            print("=" * 70)
            
        except ValueError:
            print("Invalid input. Please enter numeric values.")
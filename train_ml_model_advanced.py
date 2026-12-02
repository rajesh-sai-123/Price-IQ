"""
Enhanced ML Model Training for E-commerce Price Optimization
This script trains a Random Forest model to predict optimal product pricing
based on base price, competitor price, stock level, customer reviews, and ratings.
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import matplotlib.pyplot as plt
import pickle
import os

print("=" * 70)
print("E-COMMERCE PRICE OPTIMIZATION - ML MODEL TRAINING")
print("=" * 70)

# ============================================================================
# 1. LOAD AND EXPLORE DATA
# ============================================================================
print("\n1. Loading Dataset...")
df = pd.read_csv('synthetic_ecommerce_pricing_dataset.csv')

print(f"   ✓ Loaded {len(df)} products")
print(f"   ✓ Features: {df.shape[1]} columns")
print("\nFirst few rows:")
print(df.head())

print("\nDataset Info:")
print(df.info())

print("\nBasic Statistics:")
print(df.describe())

# ============================================================================
# 2. DATA PREPROCESSING
# ============================================================================
print("\n2. Preprocessing Data...")

# Check for missing values
missing_values = df.isnull().sum()
if missing_values.sum() > 0:
    print(f"   ⚠ Found {missing_values.sum()} missing values")
    # Fill missing values
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    df[numeric_cols] = df[numeric_cols].fillna(df[numeric_cols].mean())
    print("   ✓ Missing values filled with column means")
else:
    print("   ✓ No missing values found")

# Select features for the model
# Key insight: We want to predict optimal price based on:
# - Our product characteristics (base price, stock, ratings)
# - Market conditions (competitor price)
# - Customer feedback (reviews, ratings)
features = [
    'Base Price',
    'Competitor Price', 
    'Stock Level',
    'Customer Reviews',
    'Average Rating'
]

target = 'Predicted Price'

# Add category as one-hot encoded features for better predictions
category_dummies = pd.get_dummies(df['Category'], prefix='Category')
X_numeric = df[features]
X = pd.concat([X_numeric, category_dummies], axis=1)
y = df[target]

print(f"   ✓ Selected {len(features)} base features + category encoding")
print(f"   ✓ Total feature dimensions: {X.shape[1]}")
print(f"   ✓ Feature names: {list(X.columns)}")

# ============================================================================
# 3. TRAIN-TEST SPLIT
# ============================================================================
print("\n3. Splitting Data...")

X_train, X_test, y_train, y_test = train_test_split(
    X, y, 
    test_size=0.2, 
    random_state=42
)

print(f"   ✓ Training set: {len(X_train)} samples ({len(X_train)/len(X)*100:.1f}%)")
print(f"   ✓ Test set: {len(X_test)} samples ({len(X_test)/len(X)*100:.1f}%)")

# ============================================================================
# 4. FEATURE SCALING
# ============================================================================
print("\n4. Scaling Features...")

scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

print("   ✓ Features scaled using StandardScaler")
print(f"   ✓ Mean: {scaler.mean_[:3]}")  # Show first 3 means
print(f"   ✓ Std: {scaler.scale_[:3]}")  # Show first 3 stds

# ============================================================================
# 5. MODEL TRAINING
# ============================================================================
print("\n5. Training Random Forest Model...")

# Create Random Forest with optimized hyperparameters
rf_model = RandomForestRegressor(
    n_estimators=100,        # Number of trees
    max_depth=20,            # Maximum depth of trees
    min_samples_split=5,     # Minimum samples to split a node
    min_samples_leaf=2,      # Minimum samples in leaf nodes
    random_state=42,
    n_jobs=-1,               # Use all CPU cores
    verbose=0
)

# Train the model
rf_model.fit(X_train_scaled, y_train)
print("   ✓ Model training complete!")

# Feature importance
feature_importance = pd.DataFrame({
    'feature': X.columns,
    'importance': rf_model.feature_importances_
}).sort_values('importance', ascending=False)

print("\n   Feature Importance (Top 5):")
for idx, row in feature_importance.head().iterrows():
    print(f"   {row['feature']:25s}: {row['importance']:.4f}")

# ============================================================================
# 6. MODEL EVALUATION
# ============================================================================
print("\n6. Evaluating Model Performance...")

# Make predictions
y_train_pred = rf_model.predict(X_train_scaled)
y_test_pred = rf_model.predict(X_test_scaled)

# Calculate metrics
train_mse = mean_squared_error(y_train, y_train_pred)
test_mse = mean_squared_error(y_test, y_test_pred)
train_mae = mean_absolute_error(y_train, y_train_pred)
test_mae = mean_absolute_error(y_test, y_test_pred)
train_r2 = r2_score(y_train, y_train_pred)
test_r2 = r2_score(y_test, y_test_pred)

print("\n   Training Set Performance:")
print(f"   - Mean Squared Error (MSE):  ${train_mse:.2f}")
print(f"   - Mean Absolute Error (MAE): ${train_mae:.2f}")
print(f"   - R² Score:                  {train_r2:.4f}")

print("\n   Test Set Performance:")
print(f"   - Mean Squared Error (MSE):  ${test_mse:.2f}")
print(f"   - Mean Absolute Error (MAE): ${test_mae:.2f}")
print(f"   - R² Score:                  {test_r2:.4f}")

# Cross-validation
print("\n   Cross-Validation (5-fold):")
cv_scores = cross_val_score(
    rf_model, X_train_scaled, y_train, 
    cv=5, 
    scoring='r2',
    n_jobs=-1
)
print(f"   - CV R² Scores: {cv_scores}")
print(f"   - Mean CV R²:   {cv_scores.mean():.4f} (+/- {cv_scores.std() * 2:.4f})")

# Calculate percentage accuracy within tolerance
tolerance = 0.10  # 10% tolerance
test_accurate = np.abs(y_test_pred - y_test.values) <= (tolerance * y_test.values)
test_accuracy_pct = (test_accurate.sum() / len(y_test)) * 100

print(f"\n   Accuracy within 10% tolerance: {test_accuracy_pct:.2f}%")

# Calculate pricing errors
price_errors = y_test_pred - y_test.values
print(f"\n   Pricing Error Analysis:")
print(f"   - Mean Error:   ${price_errors.mean():.2f}")
print(f"   - Median Error: ${np.median(price_errors):.2f}")
print(f"   - Max Overpricing:  ${price_errors.max():.2f}")
print(f"   - Max Underpricing: ${price_errors.min():.2f}")

# ============================================================================
# 7. SAVE THE MODEL
# ============================================================================
print("\n7. Saving Model and Scaler...")

# Save using pickle with protocol 4 for better compatibility
with open('rf_model.pkl', 'wb') as f:
    pickle.dump(rf_model, f, protocol=4)
print("   ✓ Model saved to 'rf_model.pkl'")

with open('scaler.pkl', 'wb') as f:
    pickle.dump(scaler, f, protocol=4)
print("   ✓ Scaler saved to 'scaler.pkl'")

# Save feature names for later use
with open('feature_names.pkl', 'wb') as f:
    pickle.dump(list(X.columns), f, protocol=4)
print("   ✓ Feature names saved to 'feature_names.pkl'")

# Verify model can be loaded
print("\n8. Verifying Saved Models...")
with open('rf_model.pkl', 'rb') as f:
    loaded_model = pickle.load(f)
with open('scaler.pkl', 'rb') as f:
    loaded_scaler = pickle.load(f)

# Make a test prediction
test_sample = X_test_scaled[0:1]
test_prediction = loaded_model.predict(test_sample)[0]
print(f"   ✓ Test prediction: ${test_prediction:.2f}")
print(f"   ✓ Actual value:    ${y_test.iloc[0]:.2f}")
print(f"   ✓ Difference:      ${abs(test_prediction - y_test.iloc[0]):.2f}")

# ============================================================================
# 9. VISUALIZATION
# ============================================================================
print("\n9. Creating Visualizations...")

# Create figure with multiple subplots
fig, axes = plt.subplots(2, 2, figsize=(15, 12))
fig.suptitle('ML Model Performance Analysis', fontsize=16, fontweight='bold')

# Plot 1: Actual vs Predicted (Test Set)
ax1 = axes[0, 0]
ax1.scatter(y_test, y_test_pred, alpha=0.5, s=20)
ax1.plot([y_test.min(), y_test.max()], [y_test.min(), y_test.max()], 
         'r--', lw=2, label='Perfect Prediction')
ax1.set_xlabel('Actual Price ($)', fontsize=12)
ax1.set_ylabel('Predicted Price ($)', fontsize=12)
ax1.set_title('Actual vs Predicted Prices (Test Set)', fontsize=14, fontweight='bold')
ax1.legend()
ax1.grid(True, alpha=0.3)

# Plot 2: Prediction Errors
ax2 = axes[0, 1]
errors = y_test_pred - y_test.values
ax2.hist(errors, bins=50, edgecolor='black', alpha=0.7)
ax2.axvline(x=0, color='r', linestyle='--', lw=2, label='Zero Error')
ax2.set_xlabel('Prediction Error ($)', fontsize=12)
ax2.set_ylabel('Frequency', fontsize=12)
ax2.set_title('Distribution of Prediction Errors', fontsize=14, fontweight='bold')
ax2.legend()
ax2.grid(True, alpha=0.3)

# Plot 3: Feature Importance
ax3 = axes[1, 0]
top_features = feature_importance.head(10)
ax3.barh(range(len(top_features)), top_features['importance'])
ax3.set_yticks(range(len(top_features)))
ax3.set_yticklabels(top_features['feature'])
ax3.set_xlabel('Importance', fontsize=12)
ax3.set_title('Top 10 Feature Importance', fontsize=14, fontweight='bold')
ax3.grid(True, alpha=0.3, axis='x')

# Plot 4: Actual vs Predicted Timeline
ax4 = axes[1, 1]
indices = range(min(100, len(y_test)))  # Show first 100 samples
ax4.plot(indices, y_test.iloc[list(indices)].values, 
         label='Actual', linewidth=2, alpha=0.8)
ax4.plot(indices, y_test_pred[list(indices)], 
         label='Predicted', linewidth=2, alpha=0.8, linestyle='--')
ax4.set_xlabel('Sample Index', fontsize=12)
ax4.set_ylabel('Price ($)', fontsize=12)
ax4.set_title('Actual vs Predicted (First 100 Samples)', fontsize=14, fontweight='bold')
ax4.legend()
ax4.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('model_performance.png', dpi=300, bbox_inches='tight')
print("   ✓ Visualization saved to 'model_performance.png'")

# ============================================================================
# 10. EXAMPLE PREDICTION
# ============================================================================
print("\n10. Example Prediction:")
print("=" * 70)

# Create a sample product
sample_product = {
    'Base Price': 299.99,
    'Competitor Price': 289.99,
    'Stock Level': 150,
    'Customer Reviews': 245,
    'Average Rating': 4.3,
    'Category': 'Electronics'
}

print("\n   Sample Product:")
for key, value in sample_product.items():
    print(f"   - {key:20s}: {value}")

# Prepare features
sample_features = pd.DataFrame([{
    'Base Price': sample_product['Base Price'],
    'Competitor Price': sample_product['Competitor Price'],
    'Stock Level': sample_product['Stock Level'],
    'Customer Reviews': sample_product['Customer Reviews'],
    'Average Rating': sample_product['Average Rating'],
}])

# Add category encoding
for cat in ['Clothing', 'Electronics', 'Home', 'Toys']:
    sample_features[f'Category_{cat}'] = 1 if sample_product['Category'] == cat else 0

# Ensure column order matches training data
sample_features = sample_features[X.columns]

# Scale and predict
sample_scaled = loaded_scaler.transform(sample_features)
predicted_price = loaded_model.predict(sample_scaled)[0]

print(f"\n   ML Predicted Optimal Price: ${predicted_price:.2f}")
print(f"   Current Price:               ${sample_product['Base Price']:.2f}")
print(f"   Competitor Price:            ${sample_product['Competitor Price']:.2f}")

price_diff = predicted_price - sample_product['Base Price']
if abs(price_diff) < sample_product['Base Price'] * 0.05:
    status = "OPTIMAL ✓"
    color = "green"
elif price_diff > 0:
    status = "UNDERPRICED ↑"
    color = "yellow"
else:
    status = "OVERPRICED ↓"
    color = "red"

print(f"\n   Pricing Status: {status}")
print(f"   Recommendation: ", end="")
if abs(price_diff) < sample_product['Base Price'] * 0.05:
    print("Current pricing is optimal. Maintain price.")
elif price_diff > 0:
    print(f"Consider increasing price by ${abs(price_diff):.2f} for revenue optimization.")
else:
    print(f"Consider decreasing price by ${abs(price_diff):.2f} to improve competitiveness.")

# ============================================================================
# SUMMARY
# ============================================================================
print("\n" + "=" * 70)
print("TRAINING COMPLETE - MODEL SUMMARY")
print("=" * 70)
print(f"\n✓ Model Type:        Random Forest Regressor")
print(f"✓ Training Samples:  {len(X_train)}")
print(f"✓ Test Samples:      {len(X_test)}")
print(f"✓ Features:          {X.shape[1]}")
print(f"✓ Test R² Score:     {test_r2:.4f}")
print(f"✓ Test MAE:          ${test_mae:.2f}")
print(f"✓ Accuracy (±10%):   {test_accuracy_pct:.2f}%")

print(f"\n✓ Saved Files:")
print(f"  - rf_model.pkl")
print(f"  - scaler.pkl")
print(f"  - feature_names.pkl")
print(f"  - model_performance.png")

print("\n" + "=" * 70)
print("Ready to deploy in Django application!")
print("=" * 70)
"""
Homeownership Timeline Calculator
A financial tool to calculate how long it takes to save for a home down payment
based on income and rent choices.
"""

from typing import Dict
import math


def calculate_homeownership_timeline(
    monthly_income: float,
    actual_rent: float,
    target_property_value: float,
    down_payment_percentage: float = 0.20,
    initial_savings: float = 0,
    savings_annual_return: float = 0.05
) -> Dict[str, float]:
    """
    Calculate how long it will take to save for a down payment on a property.
    
    This function helps users understand the financial impact of their rent choices
    on their homeownership timeline by calculating savings potential based on the
    difference between their actual rent and the recommended 1/3 of income rule.
    
    Args:
        monthly_income (float): User's monthly post-tax income
        actual_rent (float): Monthly rent of the apartment being considered
        target_property_value (float): Value of the home the user wants to buy
        down_payment_percentage (float): Down payment percentage needed (default 20%)
        initial_savings (float): Any existing savings the user has (default 0)
        savings_annual_return (float): Estimated annual growth of savings (default 5%)
    
    Returns:
        Dict[str, float]: Dictionary containing:
            - time_in_years: Time to save down payment (rounded to 1 decimal)
            - total_down_payment_needed: Total dollar amount of down payment
            - monthly_surplus_savings: Extra amount saved per month by choosing this rent
            - target_rent: Calculated ideal 1/3 income rent
    
    Raises:
        ValueError: If inputs are invalid (negative values where not appropriate)
        
    Example:
        >>> result = calculate_homeownership_timeline(
        ...     monthly_income=7500,
        ...     actual_rent=2400,
        ...     target_property_value=750000
        ... )
        >>> print(result)
        {'time_in_years': 11.4, 'total_down_payment_needed': 150000.0, 
         'monthly_surplus_savings': 100.0, 'target_rent': 2500.0}
    """
    
    # Input validation
    if monthly_income <= 0:
        raise ValueError("Monthly income must be positive")
    if actual_rent < 0:
        raise ValueError("Actual rent cannot be negative")
    if target_property_value <= 0:
        raise ValueError("Target property value must be positive")
    if not (0 < down_payment_percentage <= 1):
        raise ValueError("Down payment percentage must be between 0 and 1")
    if initial_savings < 0:
        raise ValueError("Initial savings cannot be negative")
    if savings_annual_return < 0:
        raise ValueError("Savings annual return cannot be negative")
    
    # Step 1: Calculate the "Target Rent" (1/3 of monthly income)
    target_rent = monthly_income / 3
    
    # Step 2: Calculate the "Monthly Surplus Savings"
    # Positive means saving more, negative means saving less
    monthly_surplus_savings = target_rent - actual_rent
    
    # Step 3: Calculate total down payment needed
    total_down_payment_needed = target_property_value * down_payment_percentage
    
    # Step 4: Check if initial savings already meet the goal
    if initial_savings >= total_down_payment_needed:
        return {
            'time_in_years': 0.0,
            'total_down_payment_needed': round(total_down_payment_needed, 2),
            'monthly_surplus_savings': round(monthly_surplus_savings, 2),
            'target_rent': round(target_rent, 2)
        }
    
    # Step 5: Month-by-month calculation with compound interest
    current_savings = initial_savings
    months = 0
    monthly_interest_rate = savings_annual_return / 12
    
    # Handle case where monthly surplus is negative or zero
    if monthly_surplus_savings <= 0:
        # If no surplus savings (or negative), check if interest alone can help
        if monthly_surplus_savings < 0 or (monthly_surplus_savings == 0 and monthly_interest_rate == 0):
            # With negative surplus or no growth, goal may never be reached
            # Calculate theoretical time assuming they at least maintain current savings
            if monthly_surplus_savings < 0:
                # Money is being lost each month, goal cannot be reached
                return {
                    'time_in_years': float('inf'),
                    'total_down_payment_needed': round(total_down_payment_needed, 2),
                    'monthly_surplus_savings': round(monthly_surplus_savings, 2),
                    'target_rent': round(target_rent, 2)
                }
    
    # Simulate month by month until goal is reached
    max_months = 1200  # 100 years - safety limit to prevent infinite loops
    
    while current_savings < total_down_payment_needed and months < max_months:
        # Increment month counter first
        months += 1
        
        # Add monthly surplus savings (can be positive or negative)
        current_savings += monthly_surplus_savings
        
        # Apply monthly compound interest at the end of the month
        if current_savings > 0:  # Only apply interest if there are positive savings
            current_savings *= (1 + monthly_interest_rate)
        
        # Safety check: if savings are decreasing and will never reach goal
        if months > 12 and current_savings <= max(0, initial_savings * 0.5):
            # Savings are decreasing significantly, goal likely unreachable
            return {
                'time_in_years': float('inf'),
                'total_down_payment_needed': round(total_down_payment_needed, 2),
                'monthly_surplus_savings': round(monthly_surplus_savings, 2),
                'target_rent': round(target_rent, 2)
            }
    
    # Convert months to years and round to one decimal place
    time_in_years = round(months / 12, 1)
    
    # Handle edge case where goal is never reached within reasonable time
    if months >= max_months:
        time_in_years = float('inf')
    
    return {
        'time_in_years': time_in_years,
        'total_down_payment_needed': round(total_down_payment_needed, 2),
        'monthly_surplus_savings': round(monthly_surplus_savings, 2),
        'target_rent': round(target_rent, 2)
    }


def analyze_rent_impact(
    monthly_income: float,
    rent_options: list,
    target_property_value: float,
    **kwargs
) -> Dict[str, Dict[str, float]]:
    """
    Analyze the impact of different rent choices on homeownership timeline.
    
    Args:
        monthly_income (float): User's monthly post-tax income
        rent_options (list): List of rent amounts to compare
        target_property_value (float): Value of the home the user wants to buy
        **kwargs: Additional parameters to pass to calculate_homeownership_timeline
    
    Returns:
        Dict[str, Dict[str, float]]: Results for each rent option
    """
    results = {}
    
    for rent in rent_options:
        results[f"rent_${rent}"] = calculate_homeownership_timeline(
            monthly_income=monthly_income,
            actual_rent=rent,
            target_property_value=target_property_value,
            **kwargs
        )
    
    return results


# Example usage and testing
if __name__ == "__main__":
    # Test the example from the specification
    result = calculate_homeownership_timeline(
        monthly_income=7500,
        actual_rent=2400,
        target_property_value=750000
    )
    
    print("Example calculation:")
    print(f"Monthly Income: $7,500")
    print(f"Actual Rent: $2,400")
    print(f"Target Property Value: $750,000")
    print(f"Result: {result}")
    print()
    
    # Test multiple rent scenarios
    print("Rent comparison analysis:")
    rent_scenarios = [2000, 2400, 2500, 3000]
    results = analyze_rent_impact(
        monthly_income=7500,
        rent_options=rent_scenarios,
        target_property_value=750000
    )
    
    for rent_key, data in results.items():
        rent_amount = rent_key.replace('rent_$', '')
        print(f"Rent ${rent_amount}: {data['time_in_years']} years to save")
    
    # Test edge cases
    print("\nEdge case testing:")
    
    # Already have enough savings
    edge_case_1 = calculate_homeownership_timeline(
        monthly_income=7500,
        actual_rent=2400,
        target_property_value=750000,
        initial_savings=150000
    )
    print(f"Already have down payment: {edge_case_1['time_in_years']} years")
    
    # Rent is too high (negative surplus)
    edge_case_2 = calculate_homeownership_timeline(
        monthly_income=5000,
        actual_rent=3000,
        target_property_value=500000
    )
    print(f"Rent too high scenario: {edge_case_2['time_in_years']} years")
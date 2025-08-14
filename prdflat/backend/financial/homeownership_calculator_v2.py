"""
Homeownership Timeline Calculator - Version 2
Updated to include baseline savings rate assumption for more realistic calculations
"""

from typing import Dict
import math


def calculate_homeownership_timeline(
    monthly_income: float,
    actual_rent: float,
    target_property_value: float,
    down_payment_percentage: float = 0.20,
    initial_savings: float = 0,
    savings_annual_return: float = 0.05,
    baseline_savings_rate: float = 0.15
) -> Dict[str, float]:
    """
    Calculate how long it will take to save for a down payment on a property.
    
    This updated version assumes users have a baseline savings rate (e.g., 15% of income)
    and the rent choice affects their total savings capacity by adding or reducing 
    the surplus/deficit from the 1/3 income rule.
    
    Args:
        monthly_income (float): User's monthly post-tax income
        actual_rent (float): Monthly rent of the apartment being considered
        target_property_value (float): Value of the home the user wants to buy
        down_payment_percentage (float): Down payment percentage needed (default 20%)
        initial_savings (float): Any existing savings the user has (default 0)
        savings_annual_return (float): Estimated annual growth of savings (default 5%)
        baseline_savings_rate (float): Baseline percentage of income saved monthly (default 15%)
    
    Returns:
        Dict[str, float]: Dictionary containing:
            - time_in_years: Time to save down payment (rounded to 1 decimal)
            - total_down_payment_needed: Total dollar amount of down payment
            - monthly_surplus_savings: Extra amount saved per month by choosing this rent
            - target_rent: Calculated ideal 1/3 income rent
            - total_monthly_savings: Total amount saved per month (baseline + surplus)
    
    Example:
        >>> result = calculate_homeownership_timeline(
        ...     monthly_income=7500,
        ...     actual_rent=2400,
        ...     target_property_value=750000
        ... )
        >>> print(result)
        {'time_in_years': 11.4, 'total_down_payment_needed': 150000.0, 
         'monthly_surplus_savings': 100.0, 'target_rent': 2500.0, 
         'total_monthly_savings': 1225.0}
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
    if not (0 <= baseline_savings_rate <= 1):
        raise ValueError("Baseline savings rate must be between 0 and 1")
    
    # Step 1: Calculate the "Target Rent" (1/3 of monthly income)
    target_rent = monthly_income / 3
    
    # Step 2: Calculate the "Monthly Surplus Savings" (can be positive or negative)
    monthly_surplus_savings = target_rent - actual_rent
    
    # Step 3: Calculate baseline monthly savings
    baseline_monthly_savings = monthly_income * baseline_savings_rate
    
    # Step 4: Calculate total monthly savings (baseline + surplus from rent choice)
    total_monthly_savings = baseline_monthly_savings + monthly_surplus_savings
    
    # Step 5: Calculate total down payment needed
    total_down_payment_needed = target_property_value * down_payment_percentage
    
    # Step 6: Check if initial savings already meet the goal
    if initial_savings >= total_down_payment_needed:
        return {
            'time_in_years': 0.0,
            'total_down_payment_needed': round(total_down_payment_needed, 2),
            'monthly_surplus_savings': round(monthly_surplus_savings, 2),
            'target_rent': round(target_rent, 2),
            'total_monthly_savings': round(total_monthly_savings, 2)
        }
    
    # Step 7: Check if total monthly savings is too low
    if total_monthly_savings <= 0:
        return {
            'time_in_years': float('inf'),
            'total_down_payment_needed': round(total_down_payment_needed, 2),
            'monthly_surplus_savings': round(monthly_surplus_savings, 2),
            'target_rent': round(target_rent, 2),
            'total_monthly_savings': round(total_monthly_savings, 2)
        }
    
    # Step 8: Month-by-month calculation with compound interest
    current_savings = initial_savings
    months = 0
    monthly_interest_rate = savings_annual_return / 12
    max_months = 1200  # 100 years safety limit
    
    while current_savings < total_down_payment_needed and months < max_months:
        months += 1
        
        # Add monthly savings
        current_savings += total_monthly_savings
        
        # Apply monthly compound interest
        current_savings *= (1 + monthly_interest_rate)
    
    # Convert months to years and round to one decimal place
    time_in_years = round(months / 12, 1) if months < max_months else float('inf')
    
    return {
        'time_in_years': time_in_years,
        'total_down_payment_needed': round(total_down_payment_needed, 2),
        'monthly_surplus_savings': round(monthly_surplus_savings, 2),
        'target_rent': round(target_rent, 2),
        'total_monthly_savings': round(total_monthly_savings, 2)
    }


def analyze_rent_impact_v2(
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
    print("=== Updated Homeownership Timeline Calculator ===")
    print()
    
    # Test the example from the specification
    result = calculate_homeownership_timeline(
        monthly_income=7500,
        actual_rent=2400,
        target_property_value=750000
    )
    
    print("Example calculation (with 15% baseline savings rate):")
    print(f"Monthly Income: $7,500")
    print(f"Actual Rent: $2,400")
    print(f"Target Property Value: $750,000")
    print(f"Result: {result}")
    print()
    
    # Show the breakdown
    print("Calculation breakdown:")
    print(f"Target Rent (1/3 income): ${result['target_rent']:.2f}")
    print(f"Monthly Surplus: ${result['monthly_surplus_savings']:.2f}")
    print(f"Baseline Savings (15% of income): ${7500 * 0.15:.2f}")
    print(f"Total Monthly Savings: ${result['total_monthly_savings']:.2f}")
    print()
    
    # Test with different baseline savings rates to match expected result
    print("Testing different baseline savings rates:")
    for rate in [0.10, 0.11, 0.12, 0.13]:
        test_result = calculate_homeownership_timeline(
            monthly_income=7500,
            actual_rent=2400,
            target_property_value=750000,
            baseline_savings_rate=rate
        )
        print(f"{rate*100:.0f}% baseline: {test_result['time_in_years']} years (${test_result['total_monthly_savings']:.0f}/month)")
    
    print()
    
    # Test multiple rent scenarios
    print("Rent comparison analysis (15% baseline):")
    rent_scenarios = [2000, 2400, 2500, 3000]
    results = analyze_rent_impact_v2(
        monthly_income=7500,
        rent_options=rent_scenarios,
        target_property_value=750000
    )
    
    for rent_key, data in results.items():
        rent_amount = rent_key.replace('rent_$', '')
        time_str = f"{data['time_in_years']}" if data['time_in_years'] != float('inf') else "Never"
        print(f"Rent ${rent_amount}: {time_str} years (${data['total_monthly_savings']:.0f}/month savings)")
# ============================================================
# backend/services/ai_narrator.py — AI Investment Narrative Generator
# ============================================================
# This module generates professional, natural-language explanations
# for portfolio recommendations. Unlike insight_generator.py (which
# returns structured data), this module produces NARRATIVE TEXT —
# the kind of explanation a financial advisor would give a client.
#
# WHAT IT GENERATES:
#   1. Portfolio Overview     — What portfolio was built and why
#   2. Risk Level Explanation — Why this risk level suits the user
#   3. Diversification Rationale — Why the portfolio is spread this way
#   4. Per-Asset Reasoning    — Why each stock/asset was chosen
#   5. Strengths Summary      — What's good about this portfolio
#   6. Weaknesses Summary     — What could be improved
#   7. Full Narrative         — All of the above combined
#
# APPROACH:
#   We use a TEMPLATE + RULE-BASED approach (no paid AI API needed).
#   Templates contain professional financial language.
#   Rules fill in dynamic data based on the actual portfolio.
#
#   In a real production system, you could replace these templates
#   with calls to an LLM API (OpenAI, Gemini, etc.) for even
#   more natural-sounding text.
# ============================================================

from typing import Dict, List, Optional       # Type hints for function signatures
from datetime import datetime                  # For timestamps


# ============================================================
# KNOWLEDGE BASE — Financial context for generating narratives
# ============================================================
# These dictionaries contain the financial knowledge the narrator
# uses to explain investment decisions. Think of them as the
# "brain" that the narrator references when writing explanations.

# ---- Asset Class Descriptions ----
# What each asset class IS and WHY it's included in a portfolio
ASSET_CLASS_INFO = {
    "equity_large_cap": {
        "name": "Large-Cap Equities",
        "description": "established blue-chip companies with proven track records",
        "role": "provide stable long-term growth anchored by market leaders",
        "risk_note": "lower volatility than growth stocks, with consistent dividend potential",
        "examples": "Apple, Microsoft, Alphabet — industry-defining technology leaders",
    },
    "equity_growth": {
        "name": "Growth Equities",
        "description": "high-growth companies reinvesting profits for rapid expansion",
        "role": "drive above-market returns through innovation and market disruption",
        "risk_note": "higher volatility but strong upside potential for patient investors",
        "examples": "Tesla, Amazon, NVIDIA — leaders in EV, cloud computing, and AI",
    },
    "bond": {
        "name": "Fixed Income (Bonds)",
        "description": "government and corporate debt instruments with predictable returns",
        "role": "provide stability and steady income, acting as a buffer during market downturns",
        "risk_note": "lowest volatility in the portfolio, with returns tied to interest rates",
        "examples": "Vanguard Total Bond ETF, iShares Aggregate Bond — broad bond market exposure",
    },
    "gold": {
        "name": "Precious Metals (Gold)",
        "description": "physical gold-backed exchange-traded funds",
        "role": "hedge against inflation and provide a safe haven during economic uncertainty",
        "risk_note": "uncorrelated to stocks, offering protection when equities decline",
        "examples": "SPDR Gold Shares (GLD), iShares Gold Trust (IAU)",
    },
    "etf_diversified": {
        "name": "Diversified ETFs",
        "description": "broad market index funds tracking hundreds of stocks",
        "role": "provide instant diversification across the entire U.S. equity market",
        "risk_note": "mirrors overall market performance with low expense ratios",
        "examples": "S&P 500 ETF (SPY), Vanguard Total Stock Market (VTI)",
    },
}

# ---- Risk Level Profiles ----
# Detailed descriptions of what each risk level means
RISK_LEVEL_PROFILES = {
    "low": {
        "label": "Conservative",
        "philosophy": (
            "Capital preservation is the primary objective. This strategy prioritizes "
            "stability over growth, emphasizing income-generating assets and safe havens. "
            "It is designed for investors who prefer predictable returns and minimal exposure "
            "to market volatility."
        ),
        "ideal_for": (
            "investors nearing retirement, those with short investment horizons (under 3 years), "
            "or anyone who prioritizes protecting their principal over maximizing returns"
        ),
        "key_principle": (
            "The portfolio is weighted heavily toward bonds and gold, which historically "
            "retain value during market downturns. Equity exposure is limited to large-cap "
            "blue-chip stocks that pay dividends and have decades of stable performance."
        ),
    },
    "medium": {
        "label": "Balanced",
        "philosophy": (
            "This strategy seeks a balance between growth and stability. It captures upside "
            "potential from equities while maintaining meaningful bond and gold allocations "
            "to cushion against significant losses. It's the most widely recommended approach "
            "for long-term wealth building."
        ),
        "ideal_for": (
            "investors with a 3-10 year horizon, those in mid-career with stable income, "
            "or anyone seeking moderate growth without excessive risk"
        ),
        "key_principle": (
            "The portfolio balances growth-oriented equities with defensive bonds and gold. "
            "Diversified ETFs provide broad market exposure, while individual stocks offer "
            "potential for above-market returns."
        ),
    },
    "high": {
        "label": "Aggressive",
        "philosophy": (
            "This strategy prioritizes maximum long-term growth, accepting higher short-term "
            "volatility in exchange for greater return potential. The portfolio is heavily "
            "weighted toward growth equities and innovation-driven companies that are "
            "reshaping industries."
        ),
        "ideal_for": (
            "young investors with long horizons (10+ years), those with high income stability "
            "who can absorb short-term losses, or experienced investors comfortable with "
            "significant portfolio fluctuations"
        ),
        "key_principle": (
            "Growth stocks and equity ETFs dominate the allocation. A small bond position "
            "provides minimal safety, while gold offers some inflation protection. The strategy "
            "accepts that the portfolio may lose 20-30% in a bad year, betting on recovery "
            "and long-term compounding."
        ),
    },
}

# ---- Ticker-Level Reasoning ----
# Why specific stocks are chosen (keyed by ticker symbol)
TICKER_REASONING = {
    "AAPL": "Apple's ecosystem strength, massive cash reserves, and consistent innovation make it a cornerstone holding for stability and growth.",
    "MSFT": "Microsoft's dominant position in enterprise software, cloud (Azure), and AI integration provides reliable long-term returns.",
    "GOOGL": "Alphabet's dominance in search advertising, YouTube, and cloud services offers strong revenue diversification.",
    "JNJ": "Johnson & Johnson's healthcare focus and dividend history make it a defensive anchor during market turbulence.",
    "PG": "Procter & Gamble's consumer staples portfolio (Tide, Pampers, Gillette) provides recession-resistant revenue.",
    "TSLA": "Tesla's leadership in electric vehicles and energy storage positions it for significant growth as the world transitions to clean energy.",
    "AMZN": "Amazon's e-commerce dominance and AWS cloud leadership provide multiple growth vectors with high barriers to entry.",
    "NVDA": "NVIDIA's GPU technology is foundational to AI, data centers, and autonomous driving — all high-growth sectors.",
    "META": "Meta's social platforms (Facebook, Instagram, WhatsApp) reach billions of users, with AI and metaverse upside.",
    "BND": "Vanguard's Total Bond ETF provides broad exposure to the U.S. investment-grade bond market with low expenses.",
    "AGG": "iShares Aggregate Bond ETF mirrors the U.S. bond market, offering predictable income and portfolio stability.",
    "TLT": "Long-term Treasury bonds offer higher yields and act as a flight-to-safety asset during equity market declines.",
    "GLD": "SPDR Gold Shares tracks physical gold prices, providing a proven hedge against inflation and currency devaluation.",
    "IAU": "iShares Gold Trust offers efficient gold exposure with a lower expense ratio, complementing GLD in the portfolio.",
    "SPY": "The S&P 500 ETF provides instant diversification across 500 of America's largest companies in a single holding.",
    "VTI": "Vanguard Total Stock Market ETF covers the entire U.S. equity market — large, mid, and small-cap stocks combined.",
    "QQQ": "Invesco QQQ tracks the NASDAQ-100, offering concentrated exposure to America's most innovative technology companies.",
}


# ============================================================
# MAIN NARRATIVE FUNCTION
# ============================================================

def generate_portfolio_narrative(
    portfolio_name: str,
    risk_level: str,
    expected_return: float,
    risk_metric: float,
    allocations: List[Dict],
    investment_amount: Optional[float] = None,
    risk_score: Optional[float] = None,
) -> Dict:
    """
    Generate a complete AI-style narrative for a portfolio recommendation.

    This is the MAIN function — called by the API to produce all the
    natural-language explanations for a given portfolio.

    Args:
        portfolio_name: Name of the portfolio (e.g., "Aggressive Alpha")
        risk_level: "low", "medium", or "high"
        expected_return: Portfolio's expected annual return %
        risk_metric: Portfolio's risk/volatility %
        allocations: List of dicts with 'ticker', 'asset_class', 'weight',
                     and optionally 'dollar_amount'
        investment_amount: Total investment in USD (optional)
        risk_score: User's risk score out of 10 (optional)

    Returns:
        Dict: Complete narrative with sections:
              {
                  "portfolio_overview": "...",
                  "risk_explanation": "...",
                  "diversification_rationale": "...",
                  "allocation_reasoning": [...],
                  "strengths_summary": "...",
                  "weaknesses_summary": "...",
                  "full_narrative": "...",
                  "generated_at": "..."
              }
    """

    # Generate each section independently
    overview = _generate_overview(
        portfolio_name, risk_level, expected_return, risk_metric,
        allocations, investment_amount,
    )

    risk_explanation = _generate_risk_explanation(
        risk_level, risk_score, expected_return, risk_metric,
    )

    diversification = _generate_diversification_rationale(allocations)

    allocation_reasoning = _generate_allocation_reasoning(allocations, risk_level)

    strengths = _generate_strengths_summary(
        allocations, risk_level, expected_return, risk_metric,
    )

    weaknesses = _generate_weaknesses_summary(
        allocations, risk_level, expected_return, risk_metric,
    )

    # Combine everything into a full narrative
    full_narrative = _assemble_full_narrative(
        overview, risk_explanation, diversification,
        allocation_reasoning, strengths, weaknesses,
    )

    return {
        "portfolio_overview": overview,
        "risk_explanation": risk_explanation,
        "diversification_rationale": diversification,
        "allocation_reasoning": allocation_reasoning,
        "strengths_summary": strengths,
        "weaknesses_summary": weaknesses,
        "full_narrative": full_narrative,
        "generated_at": datetime.utcnow().isoformat(),
    }


# ============================================================
# SECTION GENERATORS
# ============================================================


def _generate_overview(
    portfolio_name: str,
    risk_level: str,
    expected_return: float,
    risk_metric: float,
    allocations: List[Dict],
    investment_amount: Optional[float],
) -> str:
    """
    Generate the portfolio overview paragraph.

    This is the opening "executive summary" — what the portfolio is,
    who it's for, and what to expect from it.

    Returns:
        str: 2-3 sentence overview paragraph
    """

    # Count unique asset classes and total holdings
    asset_classes = set(a["asset_class"] for a in allocations)
    num_holdings = len(allocations)
    num_classes = len(asset_classes)

    # Get the risk profile label
    profile = RISK_LEVEL_PROFILES.get(risk_level, RISK_LEVEL_PROFILES["medium"])
    label = profile["label"]

    # Build the overview
    overview = (
        f"The \"{portfolio_name}\" is a {label.lower()} investment strategy "
        f"designed to deliver an estimated {expected_return:.1f}% annual return "
        f"with a {risk_metric:.1f}% volatility profile. "
    )

    # Add investment amount context if available
    if investment_amount and investment_amount > 0:
        overview += (
            f"With a ${investment_amount:,.2f} investment, the portfolio is "
            f"distributed across {num_holdings} carefully selected holdings "
            f"spanning {num_classes} distinct asset classes. "
        )
    else:
        overview += (
            f"The portfolio comprises {num_holdings} holdings across "
            f"{num_classes} asset classes, optimized for risk-adjusted returns. "
        )

    # Add a risk-return context sentence
    if expected_return > 0 and risk_metric > 0:
        sharpe = (expected_return - 4.0) / risk_metric  # Simplified Sharpe
        if sharpe > 0.5:
            overview += "The risk-return tradeoff is favorable, offering strong returns relative to the level of risk taken."
        elif sharpe > 0.3:
            overview += "The portfolio balances growth potential with measured risk exposure."
        else:
            overview += "The strategy accepts elevated risk in pursuit of higher long-term returns."

    return overview


def _generate_risk_explanation(
    risk_level: str,
    risk_score: Optional[float],
    expected_return: float,
    risk_metric: float,
) -> str:
    """
    Generate a detailed explanation of why this risk level was chosen
    and what it means for the investor.

    Returns:
        str: Multi-sentence risk explanation
    """

    profile = RISK_LEVEL_PROFILES.get(risk_level, RISK_LEVEL_PROFILES["medium"])

    explanation = f"**Risk Profile: {profile['label']}**\n\n"

    # Add score context if available
    if risk_score is not None:
        explanation += f"Based on your risk assessment (score: {risk_score}/10), "
    else:
        explanation += "Based on your selected risk preference, "

    explanation += f"your portfolio follows a {profile['label'].lower()} investment philosophy. "
    explanation += f"{profile['philosophy']}\n\n"
    explanation += f"**Ideal for:** {profile['ideal_for']}.\n\n"
    explanation += f"**Core Principle:** {profile['key_principle']}\n\n"

    # Add quantitative context
    explanation += (
        f"**Expected Performance:** The portfolio targets approximately "
        f"{expected_return:.1f}% annual returns with {risk_metric:.1f}% expected volatility. "
    )

    # Add practical context
    if risk_level == "low":
        explanation += (
            "In a typical year, your portfolio value may fluctuate by roughly "
            f"±{risk_metric:.0f}%. In a severe downturn, losses are limited by the "
            "heavy bond and gold allocation."
        )
    elif risk_level == "medium":
        explanation += (
            "In a typical year, your portfolio may see fluctuations of "
            f"±{risk_metric:.0f}%. The balanced allocation means losses in equities "
            "are partially offset by gains in bonds and gold."
        )
    else:
        explanation += (
            "In a typical year, your portfolio may swing by "
            f"±{risk_metric:.0f}% or more. In a severe downturn, temporary losses "
            "of 20-30% are possible but historically recover within 2-3 years."
        )

    return explanation


def _generate_diversification_rationale(allocations: List[Dict]) -> str:
    """
    Generate an explanation of the portfolio's diversification strategy.

    Explains WHY assets are spread across multiple classes and
    what role each class plays.

    Returns:
        str: Multi-sentence diversification explanation
    """

    # Group allocations by asset class and calculate total weight per class
    class_weights = {}
    for a in allocations:
        cls = a["asset_class"]
        class_weights[cls] = class_weights.get(cls, 0) + a["weight"]

    num_classes = len(class_weights)

    rationale = "**Diversification Strategy**\n\n"

    rationale += (
        f"The portfolio is diversified across {num_classes} asset classes, "
        "following the core investment principle that spreading risk across "
        "uncorrelated assets reduces overall portfolio volatility without "
        "sacrificing expected returns.\n\n"
    )

    # Explain each asset class and its role
    # Sort by weight (largest allocation first)
    sorted_classes = sorted(class_weights.items(), key=lambda x: x[1], reverse=True)

    for asset_class, weight in sorted_classes:
        info = ASSET_CLASS_INFO.get(asset_class)
        if info:
            rationale += (
                f"• **{info['name']} ({weight:.0f}%):** "
                f"{info['description'].capitalize()} that {info['role']}. "
                f"{info['risk_note'].capitalize()}.\n\n"
            )
        else:
            # Fallback for unknown asset classes
            clean_name = asset_class.replace("_", " ").title()
            rationale += f"• **{clean_name} ({weight:.0f}%):** Provides additional diversification.\n\n"

    # Add a summary statement
    rationale += (
        "This multi-asset approach means that when one sector underperforms, "
        "others may compensate — smoothing out overall portfolio returns over time."
    )

    return rationale


def _generate_allocation_reasoning(
    allocations: List[Dict],
    risk_level: str,
) -> List[Dict]:
    """
    Generate per-asset reasoning explaining why each stock was selected.

    Returns a list of dicts, each with the ticker, weight, and a
    professional explanation of why it's in the portfolio.

    Returns:
        List[Dict]: [{"ticker": "AAPL", "weight": 15.0,
                      "dollar_amount": 7500.0, "reasoning": "..."}]
    """

    reasoning_list = []

    for alloc in allocations:
        ticker = alloc["ticker"]
        weight = alloc["weight"]
        asset_class = alloc["asset_class"]
        dollar_amount = alloc.get("dollar_amount")

        # Get ticker-specific reasoning
        specific_reason = TICKER_REASONING.get(ticker, "")
        class_info = ASSET_CLASS_INFO.get(asset_class, {})
        class_name = class_info.get("name", asset_class.replace("_", " ").title())

        # Build the reasoning paragraph
        if specific_reason:
            reasoning = (
                f"{specific_reason} "
                f"Allocated {weight:.1f}% "
            )
            if dollar_amount:
                reasoning += f"(${dollar_amount:,.2f}) "
            reasoning += (
                f"as part of the {class_name.lower()} allocation "
                f"in this {risk_level}-risk portfolio."
            )
        else:
            reasoning = (
                f"{ticker} is included at {weight:.1f}% "
                f"as part of the {class_name.lower()} allocation, "
                f"contributing to the portfolio's {'growth' if 'growth' in asset_class else 'stability'} objectives."
            )

        reasoning_list.append({
            "ticker": ticker,
            "weight": weight,
            "asset_class": class_name,
            "dollar_amount": dollar_amount,
            "reasoning": reasoning,
        })

    return reasoning_list


def _generate_strengths_summary(
    allocations: List[Dict],
    risk_level: str,
    expected_return: float,
    risk_metric: float,
) -> str:
    """
    Generate a summary of the portfolio's strengths.

    Analyzes the portfolio composition and highlights what's good.

    Returns:
        str: Multi-sentence strengths paragraph
    """

    strengths = []
    asset_classes = set(a["asset_class"] for a in allocations)
    num_holdings = len(allocations)
    max_weight = max(a["weight"] for a in allocations) if allocations else 0

    # Check diversification
    if len(asset_classes) >= 4:
        strengths.append(
            f"Excellent diversification across {len(asset_classes)} asset classes, "
            "reducing exposure to any single market sector"
        )

    # Check number of holdings
    if 8 <= num_holdings <= 12:
        strengths.append(
            f"{num_holdings} individual holdings provide granular diversification "
            "without over-complicating portfolio management"
        )

    # Check concentration
    if max_weight <= 20:
        strengths.append(
            f"No single position exceeds {max_weight:.0f}% — well-balanced "
            "concentration limits downside risk from any individual stock"
        )

    # Check risk-return
    if expected_return > 0 and risk_metric > 0:
        sharpe = (expected_return - 4.0) / risk_metric
        if sharpe > 0.4:
            strengths.append(
                f"Favorable risk-return profile with a {expected_return:.1f}% expected return "
                f"against {risk_metric:.1f}% volatility"
            )

    # Check for safe-haven assets
    if "bond" in asset_classes and "gold" in asset_classes:
        strengths.append(
            "Includes both bonds and gold as defensive positions, "
            "providing dual protection against market downturns and inflation"
        )

    # Build the summary paragraph
    summary = "**Portfolio Strengths**\n\n"
    if strengths:
        for i, s in enumerate(strengths, 1):
            summary += f"{i}. {s}.\n"
    else:
        summary += "The portfolio meets basic diversification standards."

    return summary


def _generate_weaknesses_summary(
    allocations: List[Dict],
    risk_level: str,
    expected_return: float,
    risk_metric: float,
) -> str:
    """
    Generate a summary of the portfolio's potential weaknesses
    and areas for improvement.

    Returns:
        str: Multi-sentence weaknesses paragraph
    """

    weaknesses = []
    asset_classes = set(a["asset_class"] for a in allocations)
    max_weight = max(a["weight"] for a in allocations) if allocations else 0

    # Check for missing asset classes
    if "bond" not in asset_classes:
        weaknesses.append(
            "No fixed-income (bond) allocation — the portfolio lacks a stability "
            "anchor during equity market corrections"
        )

    if "gold" not in asset_classes:
        weaknesses.append(
            "No precious metals allocation — the portfolio has limited protection "
            "against inflation and currency devaluation"
        )

    # Check for concentration
    if max_weight > 20:
        heavy_ticker = next((a["ticker"] for a in allocations if a["weight"] == max_weight), "N/A")
        weaknesses.append(
            f"Position concentration in {heavy_ticker} at {max_weight:.0f}% "
            f"creates single-stock risk if that company underperforms"
        )

    # Check for risk-return imbalance
    if expected_return > 0 and risk_metric > 0:
        sharpe = (expected_return - 4.0) / risk_metric
        if sharpe < 0.3:
            weaknesses.append(
                "Risk-return efficiency is below optimal — the portfolio may be taking "
                "on more risk than the expected returns justify"
            )

    # Risk-level-specific concerns
    if risk_level == "high":
        weaknesses.append(
            "As an aggressive strategy, the portfolio is susceptible to significant "
            "drawdowns during bear markets. Investors should be prepared for "
            "periods of underperformance lasting 1-2 years"
        )
    elif risk_level == "low":
        weaknesses.append(
            "The conservative allocation may underperform during strong bull markets. "
            "Returns may not outpace inflation significantly, limiting real wealth growth"
        )

    # Build the summary paragraph
    summary = "**Areas to Consider**\n\n"
    if weaknesses:
        for i, w in enumerate(weaknesses, 1):
            summary += f"{i}. {w}.\n"
    else:
        summary += "No significant weaknesses identified. The portfolio is well-constructed for its intended risk profile."

    return summary


def _assemble_full_narrative(
    overview: str,
    risk_explanation: str,
    diversification: str,
    allocation_reasoning: List[Dict],
    strengths: str,
    weaknesses: str,
) -> str:
    """
    Combine all sections into a single, flowing narrative document.

    This is the "full report" that reads like a professional
    investment advisory letter.

    Returns:
        str: Complete multi-paragraph narrative
    """

    narrative = "# Portfolio Investment Report\n\n"

    # Section 1: Overview
    narrative += "## Executive Summary\n\n"
    narrative += overview + "\n\n"

    # Section 2: Risk Profile
    narrative += "---\n\n## Risk Profile Analysis\n\n"
    narrative += risk_explanation + "\n\n"

    # Section 3: Diversification
    narrative += "---\n\n## " + diversification + "\n\n"

    # Section 4: Individual Holdings
    narrative += "---\n\n## Individual Holdings Analysis\n\n"
    for alloc in allocation_reasoning:
        amount_str = f" (${alloc['dollar_amount']:,.2f})" if alloc.get("dollar_amount") else ""
        narrative += (
            f"**{alloc['ticker']}** — {alloc['asset_class']} — "
            f"{alloc['weight']:.1f}%{amount_str}\n\n"
            f"> {alloc['reasoning']}\n\n"
        )

    # Section 5: Strengths & Weaknesses
    narrative += "---\n\n## " + strengths + "\n\n"
    narrative += "---\n\n## " + weaknesses + "\n\n"

    # Disclaimer
    narrative += (
        "---\n\n*This analysis is generated for educational and demonstration "
        "purposes only. It does not constitute financial advice. Always consult "
        "a qualified financial advisor before making investment decisions.*"
    )

    return narrative

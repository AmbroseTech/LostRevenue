import React from "react";
import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { RevenueCalculatorWidget } from "@/components/RevenueCalculatorWidget";
import { FindingCard } from "@/components/FindingCard";
import { ScoreRing } from "@/components/ScoreRing";
import { GoogleAuthButton } from "@/components/GoogleAuthButton";
import LandingPage from "@/app/page";

describe("LostRevenue Frontend Components", () => {
  it("renders landing page with core headline, CTAs, and zero payment provider branding", () => {
    const { container } = render(<LandingPage />);
    expect(screen.getByText(/Your website might be losing customers\. Find out why\./i)).toBeInTheDocument();
    expect(screen.getAllByText(/Analyze your website/i).length).toBeGreaterThan(0);
    expect(container.textContent?.toLowerCase()).not.toContain("pesapal");
  });

  it("calculates baseline and hypothetical scenarios accurately in RevenueCalculatorWidget", () => {
    render(<RevenueCalculatorWidget compact />);
    expect(screen.getByText(/\$20,000 \/ mo/i)).toBeInTheDocument();
    expect(screen.getByText(/Hypothetical Model/i)).toBeInTheDocument();
  });

  it("renders FindingCard with evidence, location, and recommended fix", () => {
    render(
      <FindingCard
        finding={{
          id: "f1",
          affected_page: "https://example.com",
          location: "Hero Section",
          category: "messaging",
          finding_type: "heuristic_ux",
          title: "Generic homepage headline",
          description: "Headline does not specify target customer.",
          evidence: 'Observed H1: "Next-Gen Solutions"',
          why_it_matters: "Visitors bounce when value is unclear.",
          affected_visitors: "First-time visitors",
          disrupted_action: "Hero engagement",
          recommended_fix: "Rewrite H1 with target audience and outcome.",
          severity: "high",
          confidence: "medium",
          implementation_difficulty: "easy",
          priority_score: 78,
          suggested_priority: "high",
        }}
      />
    );
    expect(screen.getByText("Generic homepage headline")).toBeInTheDocument();
    expect(screen.getByText(/Observed H1/i)).toBeInTheDocument();
    expect(screen.getByText(/78\/100/)).toBeInTheDocument();
  });

  it("renders ScoreRing with numeric score", () => {
    render(<ScoreRing score={82} />);
    expect(screen.getByText("82")).toBeInTheDocument();
  });

  it("renders GoogleAuthButton for sign in and sign up", () => {
    const { rerender } = render(<GoogleAuthButton mode="signin" />);
    expect(screen.getByRole("button", { name: /Continue with Google/i })).toBeInTheDocument();
    rerender(<GoogleAuthButton mode="signup" />);
    expect(screen.getByRole("button", { name: /Sign up with Google/i })).toBeInTheDocument();
  });
});

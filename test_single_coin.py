"""
Quick Single Coin Test
Created: 2026-02-07
Writer: J.Ekrami, Co-writer: Gemini AI
Version: 1.0

Test a single coin to verify the fix works.
"""

import sys
from utils.logger import setup_logging
from decision.decision_engine import DecisionEngine

def main():
    """Test Bitcoin analysis"""
    setup_logging()
    
    print("\n" + "="*80)
    print("TESTING BITCOIN ANALYSIS")
    print("="*80 + "\n")
    
    engine = DecisionEngine()
    
    try:
        result = engine.make_decision('bitcoin', 'BTC')
        
        print("\n" + "="*80)
        print("SUCCESS! Analysis completed without errors")
        print("="*80)
        print(f"\nDecision: {result['decision']['action']}")
        print(f"Confidence: {result['decision']['confidence']}%")
        print(f"\nReasoning: {result['decision']['reasoning']}")
        print(f"\nTechnical: {result['technical_analysis']['signal']} ({result['technical_analysis']['confidence']}%)")
        print(f"Fundamental: {result['fundamental_analysis']['signal']} ({result['fundamental_analysis']['confidence']}%)")
        print("\n" + "="*80)
        return 0
    except Exception as e:
        print("\n" + "="*80)
        print("FAILED!")
        print("="*80)
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())

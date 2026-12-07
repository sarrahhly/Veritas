import subprocess
import json
import pathlib
import sys

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]
BACKTEST_SCRIPT = PROJECT_ROOT / "backtest" / "run_backtest.py"
SUMMARY_PATH = PROJECT_ROOT / "backtest_summary.json"

def test_backtest_summary():
    # Run the backtest script using current python interpreter
    result = subprocess.run([sys.executable, str(BACKTEST_SCRIPT)], capture_output=True, text=True)
    assert result.returncode == 0, f"Backtest script failed: {result.stderr}"
    
    # Load summary
    with open(SUMMARY_PATH, "r", encoding="utf-8") as f:
        summary = json.load(f)
        
    # Expected models
    assert "Beneish" in summary and "Altman" in summary
    
    for model in ["Beneish", "Altman"]:
        for metric in ["TP", "FP", "FN", "TN"]:
            assert metric in summary[model]
        # Verify non-negotiable: NO precision or recall in summary
        assert "precision" not in summary[model]
        assert "recall" not in summary[model]
        assert "f1" not in summary[model]

    # Sanity checks on counts:
    # 5 cases total (Bhushan, Kingfisher, Amtek, Cox & Kings, Satyam)
    total_cases_altman = summary["Altman"]["TP"] + summary["Altman"]["FN"]
    total_controls_altman = summary["Altman"]["FP"] + summary["Altman"]["TN"]
    assert total_cases_altman == 5
    assert total_controls_altman == 1
    
    # Altman must have exactly 1 documented failure (Satyam FN = 1)
    assert summary["Altman"]["FN"] == 1
    assert summary["Altman"]["TP"] == 4

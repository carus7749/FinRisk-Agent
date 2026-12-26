"""Render a second locale from the shared workbench template."""
from pathlib import Path
import json
import re

ROOT = Path(__file__).parent


def english_page():
    labels = json.loads((ROOT/"en.json").read_text())
    page = (ROOT/"index.html").read_text()
    page = re.sub(r'[^<>"\x27\n]*[一-龥][^<>"\x27\n]*',lambda m:labels[m[0]],page)
    return (page.replace('lang="zh"', 'lang="en"')
            .replace('href="/en"', 'href="/"').replace('>English</a>', '>中文</a>')
            .replace("fact.label+'  /  '+fact.name","fact.name")
            .replace('r.error);return',"'No exact match. Check the fiscal year and supported line items.');return")
            .replace("result.notice)","result.notice)").replace("'p',result.notice","'p','No verified answer. Review the source excerpts below.'")
            .replace("typeof data.detail==='string'?data.detail", "typeof data.detail==='string' && !/[一-龥]/.test(data.detail)?data.detail")
            .replace("Check the input","No result. Check the input, data files and service configuration.")
            .replace('<main>','<style>#dash .bin{grid-template-columns:78px 1fr 52px 50px}#dash h2{font-size:17px}article{font-size:14px}#status{margin-left:8px}</style><main>'))


def english_draft(local,prior):
    if "memo" not in local:
        return "\n".join([
            f"UCI row {local['sample_id']} · Fold {local['fold']}",
            f"Score {local['score']:.4f} · Rank {local['rank']} within fold",
            "", "Top contributions to log-odds",
            *(f"{name}: {v:+.4f}" for name,v in local["top"]),
            "", "Historical, uncalibrated score. Contributions do not establish causality."])
    m = local["memo"]
    lines = [f"{m['company']} · {m['period']} · Synthetic statement",
             f"Current assets: CNY {m['current_assets']*10000:,}",
             f"Current liabilities: CNY {m['current_liabilities']*10000:,}",
             f"Working capital: CNY {(m['current_assets']-m['current_liabilities'])*10000:,}",
             f"Current ratio: {m['current_ratio']:.2f}"]
    if prior and prior["current_ratio"] is not None:
        lines.append(f"Change from {prior['period']}: {m['current_ratio']-prior['current_ratio']:+.2f}")
    else:
        lines.append("Prior quarter unavailable.")
    lines.extend(["","Below the 1.00 review threshold. Check cash flow and debt maturities."
                  if m["status"]=="review_required" else "The liquidity rule did not trigger."])
    return "\n".join(lines)

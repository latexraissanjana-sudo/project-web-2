"""Pure Python 3.11 PDF 1.4 generator for the Teacher Demo Script & Viva Guide.

Produces: public/assets/XAI_Fraud_Detection_Teacher_Demo_Script.pdf (7-page A4 PDF).
Zero external dependencies.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_guide_pdf import (
    AMBER,
    AMBER_BG,
    BORDER,
    CONTENT_W,
    GREEN,
    GREEN_BG,
    INK,
    MARGIN,
    MUTED,
    NAVY,
    PAGE_H,
    PAGE_W,
    PANEL_BG,
    RISK,
    RISK_BG,
    SAFE,
    SAFE_BG,
    SECONDARY,
    SOFT_BG,
    WHITE,
    PageCanvas,
    PdfBuilder,
    draw_fit_image,
    estimate_width,
    wrap_text,
)


def add_script_chrome(page: PageCanvas, page_num: int, total_pages: int, section_label: str) -> None:
    page.rect(0, 0, PAGE_W, 5, fill=NAVY)
    page.text(MARGIN, 24, "XAI Fraud Detection  |  Teacher Demo Script & Viva Guide", size=8.3, font="F2", color=MUTED)
    page.text(PAGE_W - MARGIN, 24, section_label, size=8.3, font="F1", color=MUTED, align="right")
    page.line(MARGIN, 40, PAGE_W - MARGIN, 40, color=BORDER, width=0.75)

    page.line(MARGIN, PAGE_H - 42, PAGE_W - MARGIN, PAGE_H - 42, color=BORDER, width=0.75)
    page.text(MARGIN, PAGE_H - 31, "Live Presentation Script  -  Keep this beside you during your demo", size=8, color=MUTED)
    page.text(PAGE_W - MARGIN, PAGE_H - 31, f"Page {page_num} of {total_pages}", size=8, font="F2", color=MUTED, align="right")


def heading(page: PageCanvas, y: float, tag: str, title: str, subtitle: str = "") -> float:
    page.text(MARGIN, y, tag, size=8.4, font="F2", color=NAVY)
    y += 14
    page.text(MARGIN, y, title, size=18.5, font="F2", color=INK)
    y += 26
    if subtitle:
        y = page.paragraph(MARGIN, y, subtitle, CONTENT_W, size=9.8, leading=14.0, color=SECONDARY)
        y += 8
    return y


def say_box(page: PageCanvas, x: float, y: float, w: float, label: str, quote: str) -> float:
    lines = wrap_text(quote, w - 28, 9.2, bold=False)
    h = 26 + len(lines) * 13.5 + 10
    page.rounded_rect(x, y, w, h, r=6, fill=SAFE_BG, stroke=(0.74, 0.85, 0.96))
    page.text(x + 14, y + 10, label, size=7.8, font="F2", color=SAFE)
    cy = y + 25
    for ln in lines:
        page.text(x + 14, cy, ln, size=9.2, font="F1", color=INK)
        cy += 13.5
    return y + h


def click_say_card(
    page: PageCanvas,
    y: float,
    step_num: str,
    title: str,
    action_text: str,
    say_text: str,
) -> float:
    action_lines = wrap_text(action_text, CONTENT_W - 76, 8.6, bold=True)
    say_lines = wrap_text(say_text, CONTENT_W - 76, 8.9, bold=False)
    h = 28 + len(action_lines) * 12.2 + 10 + len(say_lines) * 12.8 + 14

    page.rounded_rect(MARGIN, y, CONTENT_W, h, r=7, fill=WHITE, stroke=BORDER)
    # Number badge
    page.circle(MARGIN + 22, y + 24, 11.5, fill=NAVY)
    page.text(MARGIN + 22, y + 19.5, step_num, size=9.5, font="F2", color=WHITE, align="center")

    tx = MARGIN + 44
    page.text(tx, y + 11, title, size=10.2, font="F2", color=INK)

    cy = y + 28
    page.text(tx, cy, "CLICK:", size=7.6, font="F2", color=AMBER)
    ax = tx + 34
    for i, ln in enumerate(action_lines):
        if i == 0:
            # First line fits next to CLICK:
            page.text(ax, cy - 0.5, ln, size=8.4, font="F2", color=INK)
        else:
            page.text(tx, cy, ln, size=8.4, font="F2", color=INK)
        cy += 12.2

    cy += 5
    # Subtle divider inside card
    page.line(tx, cy - 2, PAGE_W - MARGIN - 16, cy - 2, color=BORDER, width=0.5)
    cy += 4
    page.text(tx, cy, "SAY:", size=7.6, font="F2", color=SAFE)
    sx = tx + 26
    for i, ln in enumerate(say_lines):
        if i == 0:
            # Ensure short first line doesn't clip
            page.text(sx, cy - 0.5, ln, size=8.7, font="F1", color=SECONDARY)
        else:
            page.text(tx, cy, ln, size=8.7, font="F1", color=SECONDARY)
        cy += 12.8

    return y + h


def compact_click_say(
    page: PageCanvas,
    y: float,
    step_num: str,
    title: str,
    action_text: str,
    say_text: str,
) -> float:
    action_lines = wrap_text(f"SHOW / CLICK:  {action_text}", CONTENT_W - 60, 8.5, bold=True)
    say_lines = wrap_text(f'SAY:  "{say_text}"', CONTENT_W - 60, 8.8, bold=False)
    h = 26 + len(action_lines) * 12.0 + 7 + len(say_lines) * 12.6 + 13

    page.rounded_rect(MARGIN, y, CONTENT_W, h, r=7, fill=WHITE, stroke=BORDER)
    page.circle(MARGIN + 22, y + 23, 11, fill=NAVY)
    page.text(MARGIN + 22, y + 18.5, step_num, size=9.4, font="F2", color=WHITE, align="center")

    tx = MARGIN + 44
    page.text(tx, y + 10, title, size=10.0, font="F2", color=INK)
    cy = y + 26
    for ln in action_lines:
        page.text(tx, cy, ln, size=8.3, font="F2", color=AMBER)
        cy += 12.0
    cy += 3
    page.rounded_rect(tx - 4, cy - 2, CONTENT_W - 56, len(say_lines) * 12.6 + 8, r=4, fill=SAFE_BG, stroke=(0.82, 0.89, 0.96), line_width=0.5)
    cy += 3
    for ln in say_lines:
        page.text(tx + 2, cy, ln, size=8.6, font="F1", color=INK)
        cy += 12.6
    return y + h


def build_demo_pdf() -> str:
    pdf = PdfBuilder()
    total_pages = 7

    img_cover = pdf.register_image("ImCover", "src/assets/images/guide_cover_xai_1798485487752.jpg")
    img_how = pdf.register_image("ImHow", "src/assets/images/guide_how_it_works_1798485489084.jpg")
    img_shap = pdf.register_image("ImShap", "src/assets/images/guide_shap_bars_1798485490787.jpg")
    img_review = pdf.register_image("ImReview", "src/assets/images/guide_analyst_review_1798485489880.jpg")

    # =========================================================================
    # PAGE 1: COVER + 3-MINUTE GAME PLAN
    # =========================================================================
    p = pdf.new_page()
    p.rect(0, 0, PAGE_W, PAGE_H, fill=SOFT_BG)
    p.rect(0, 0, PAGE_W, 8, fill=NAVY)

    p.text(MARGIN, 52, "PRESENTATION & LIVE DEMO SCRIPT", size=9.8, font="F2", color=NAVY)
    p.text(MARGIN, 78, "How to Explain Your", size=31, font="F2", color=INK)
    p.text(MARGIN, 114, "Project to Your Teacher", size=31, font="F2", color=NAVY)

    p.paragraph(
        MARGIN,
        162,
        "A simple, word-for-word guide for demonstrating the Explainable AI (XAI) "
        "for Fraud Detection web app - with exact buttons to click, exact sentences to say, "
        "and ready-made answers to teacher questions.",
        CONTENT_W - 20,
        size=11.4,
        leading=17.0,
        color=SECONDARY,
    )

    draw_fit_image(p, "ImCover", img_cover[0], img_cover[1], MARGIN, 232, CONTENT_W, 255, border=True)

    # 3-Minute Demo Timeline
    ty = 516
    p.text(MARGIN, ty, "Your Easy 3-Minute Demo Plan", size=11.5, font="F2", color=INK)
    ty += 22
    slots = [
        ("0:00 - 0:45", "1. Opening", "State the problem & doctor analogy", "Page 2"),
        ("0:45 - 1:30", "2. Overview", "Compare 3 models & drag threshold slider", "Page 3"),
        ("1:30 - 2:30", "3. Live Score", "Show red/blue bars & what-if check", "Page 4"),
        ("2:30 - 3:30", "4. Verify & End", "Run 5/5 tests & give closing line", "Page 5"),
    ]
    sw = (CONTENT_W - 24) / 4
    for i, (time_s, name, desc, pg) in enumerate(slots):
        sx = MARGIN + i * (sw + 8)
        p.rounded_rect(sx, ty, sw, 92, r=6, fill=WHITE, stroke=BORDER)
        p.rect(sx, ty, sw, 22, fill=NAVY if i == 2 else PANEL_BG)
        p.text(sx + sw / 2, ty + 6, time_s, size=8.0, font="F2", color=WHITE if i == 2 else NAVY, align="center")
        p.text(sx + 10, ty + 30, name, size=9.4, font="F2", color=INK)
        p.paragraph(sx + 10, ty + 46, desc, sw - 20, size=7.9, leading=11.0, color=SECONDARY)
        p.text(sx + 10, ty + 74, pg, size=7.8, font="F2", color=SAFE)

    # 3 golden confidence tips
    cy = 648
    p.rounded_rect(MARGIN, cy, CONTENT_W, 92, r=7, fill=GREEN_BG, stroke=(0.74, 0.89, 0.78))
    p.text(MARGIN + 16, cy + 14, "3 Tips to Feel 100% Confident", size=10.5, font="F2", color=GREEN)
    p.text(MARGIN + 16, cy + 34, "1. Speak slowly and use everyday words - you do NOT need to memorize Python code.", size=9.0, color=INK)
    p.text(MARGIN + 16, cy + 51, "2. Let the live app do the talking - click clearly and point at the red and blue bars.", size=9.0, color=INK)
    p.text(MARGIN + 16, cy + 68, "3. Be honest about synthetic data - teachers love honest, realistic engineering answers.", size=9.0, color=INK)

    p.text(MARGIN, PAGE_H - 52, "Page 6: Top 8 Viva Q&As    |    Page 7: 1-Page Printable Pocket Cheat Sheet", size=8.6, font="F2", color=NAVY)
    p.text(MARGIN, PAGE_H - 35, "Rajeev Institute of Technology, Hassan  -  Dept. of ISE  -  VTU 2026-27", size=8.2, color=MUTED)

    # =========================================================================
    # PAGE 2: OPENING LINES & BIG IDEA (0:00 - 0:45)
    # =========================================================================
    p = pdf.new_page()
    add_script_chrome(p, 2, total_pages, "Part 1: Opening Lines (0:00 - 0:45)")
    y = heading(
        p, 58, "MINUTE 0:00 - 0:45", "Start Simple: Your Opening Lines",
        "Before clicking anything complex, take 30 to 40 seconds to explain the problem and why "
        "your project exists. Read these lines naturally - you can keep it in your own voice."
    )

    y = say_box(
        p, MARGIN, y, CONTENT_W,
        "SAY 1  -  GREETING & TITLE",
        '"Good morning ma\'am / sir. Our project is called Explainable AI for Fraud Detection. '
        'Instead of just predicting whether a card payment is fraud, our web app clearly explains '
        'WHY a payment looked risky or safe."'
    )
    y += 14

    y = say_box(
        p, MARGIN, y, CONTENT_W,
        "SAY 2  -  THE PROBLEM (EASY DOCTOR ANALOGY)",
        '"Normal machine learning models work like a black box - they just print a score like 0.80 '
        'and block the card without giving a reason. That is like a doctor saying you are sick without '
        'telling you why. Our system fixes that by showing the exact clues behind every alert, so a '
        'bank analyst can verify before blocking a genuine customer."'
    )
    y += 18

    draw_fit_image(p, "ImHow", img_how[0], img_how[1], MARGIN, y, CONTENT_W, 200, border=True)
    y += 216

    y = say_box(
        p, MARGIN, y, CONTENT_W,
        "SAY 3  -  WHAT HAPPENS IN 3 SIMPLE STEPS",
        '"In simple words, our web app works in 3 steps. First, it reads 8 payment clues like amount, '
        'time of day, distance from home, spending ratio, new device, international flag, and account age - '
        'with zero personal names or card numbers. Second, our machine learning model gives a risk score '
        'from 0 to 1. Third, our exact Shapley explainer tests all 256 combinations of clues to show which '
        'clues pushed the risk UP in red and which pushed it DOWN in blue."'
    )
    y += 18

    # Architecture note box (1 sentence!)
    p.rounded_rect(MARGIN, y, CONTENT_W, 78, r=7, fill=PANEL_BG, stroke=BORDER)
    p.text(MARGIN + 16, y + 13, "Optional Technical Line (Only If Your Teacher Asks 'How Is It Built?')", size=9.6, font="F2", color=NAVY)
    p.paragraph(
        MARGIN + 16, y + 32,
        '"The frontend is built in React and TypeScript. Requests go through an Express server to our '
        'pure Python 3.11 machine learning engine, which trains Logistic Regression, Random Forest, and '
        'Gradient Boosting on 40,000 synthetic transactions (1.53% fraud rate) and computes exact Shapley values."',
        CONTENT_W - 32, size=8.9, leading=13.0, color=INK
    )

    y += 96
    p.rounded_rect(MARGIN, y, CONTENT_W, 44, r=6, fill=GREEN_BG, stroke=(0.74, 0.89, 0.78))
    p.text(MARGIN + 14, y + 10, "Quick Check Before Starting Your Demo:", size=9.0, font="F2", color=GREEN)
    p.text(MARGIN + 14, y + 25, "Open the app a minute early so Python finishes its ~19-second training and lands cleanly on Overview.", size=8.6, color=SECONDARY)

    # =========================================================================
    # PAGE 3: LIVE DEMO PART 1 - OVERVIEW PAGE (0:45 - 1:30)
    # =========================================================================
    p = pdf.new_page()
    add_script_chrome(p, 3, total_pages, "Part 2: Overview Demo (0:45 - 1:30)")
    y = heading(
        p, 58, "MINUTE 0:45 - 1:30", "Live Demo Part 1: The Overview Page",
        "Stay on the Overview tab and walk through these 4 clicks from top to bottom. "
        "This proves you understand class imbalance and threshold trade-offs."
    )

    y = compact_click_say(
        p, y, "1",
        "Introduce the Dataset & Why Accuracy Lies",
        "Point at the top summary line (40,000 synthetic transactions, 1.53% fraud rate) and the 5 KPI boxes.",
        "Here we have 40,000 synthetic transactions with only 1.53% fraud. We split them into training, "
        "validation, and 12,000 test records. Because fraud is so rare, accuracy alone is misleading - "
        "if a dumb model simply said 'not fraud' every time, it would still look 98.5% accurate! "
        "So we look at Precision, Recall, F1-score, and PR-AUC instead."
    )
    y += 12

    y = compact_click_say(
        p, y, "2",
        "Compare the 3 Models",
        "Point at the Model Comparison bar chart and table (Logistic Regression, Random Forest, Gradient Boosting).",
        "We trained three models: Logistic Regression as a simple baseline, Random Forest, and Gradient Boosting. "
        "Gradient Boosting was automatically selected using validation PR-AUC so that we pick our model fairly "
        "without peeking at the test set."
    )
    y += 12

    y = compact_click_say(
        p, y, "3",
        "Slide the Alert Threshold Live (Teachers LOVE This!)",
        "Drag the Alert Threshold Slider LEFT (near 0.05), pause 1 second, then drag it RIGHT (near 0.50), then click 'Val optimal'.",
        "Watch what happens when I drag this threshold cutoff. If I lower it to 0.05, we catch MORE real frauds "
        "but raise many MORE false alarms for honest customers. If I raise it to 0.50, false alarms drop, "
        "but real frauds slip through. Clicking 'Val optimal' restores the best F1 balance chosen on validation."
    )
    y += 12

    y = compact_click_say(
        p, y, "4",
        "Show the Confusion Matrix & Global Importance",
        "Point at the 4-box Confusion Matrix, then glance at Global Feature Importance on the right.",
        "This matrix separates Caught Fraud in green, Missed Fraud in light red, and False Alarms in amber. "
        "On the right, Global Feature Importance averages the Shapley values across test payments to show "
        "which clues matter most overall for this model."
    )
    y += 16

    # Visual mini cheat-sheet for Precision vs Recall
    p.rounded_rect(MARGIN, y, CONTENT_W, 92, r=7, fill=PANEL_BG, stroke=BORDER)
    p.text(MARGIN + 16, y + 14, "If You Forget Precision vs Recall - Use These 2 Tiny Lines:", size=9.8, font="F2", color=NAVY)
    p.text(MARGIN + 16, y + 36, "Precision  =", size=9.2, font="F2", color=INK)
    p.text(MARGIN + 84, y + 36, '"Out of the alerts we raised, how many were ACTUALLY fraud?"', size=9.2, color=SECONDARY)
    p.text(MARGIN + 16, y + 54, "Recall       =", size=9.2, font="F2", color=INK)
    p.text(MARGIN + 84, y + 54, '"Out of ALL real frauds, how many did we CATCH?"', size=9.2, color=SECONDARY)
    p.text(MARGIN + 16, y + 72, "PR-AUC     =", size=9.2, font="F2", color=INK)
    p.text(MARGIN + 84, y + 72, '"Overall ranking score made specifically for rare events like fraud."', size=9.2, color=SECONDARY)

    # =========================================================================
    # PAGE 4: LIVE DEMO PART 2 - SCORE & EXPLAIN (1:30 - 2:30)
    # =========================================================================
    p = pdf.new_page()
    add_script_chrome(p, 4, total_pages, "Part 3: Score & Explain (1:30 - 2:30)")
    y = heading(
        p, 58, "MINUTE 1:30 - 2:30  (MOST IMPORTANT PART)", "Live Demo Part 2: Score & Explain",
        "This is the highlight of your entire presentation. Move slowly here so your teacher can "
        "watch the red and blue explanation bars clearly."
    )

    draw_fit_image(p, "ImShap", img_shap[0], img_shap[1], MARGIN, y, CONTENT_W, 114, border=True)
    y += 126

    y = compact_click_say(
        p, y, "1",
        "Load the Flagged Benchmark Payment",
        "Click 'Score & Explain' in the left sidebar, then click 'Report Fig. 7.3 Flagged Case'.",
        "Now let's test a single suspicious payment from our report. It is Rs. 11,768 at 1:00 AM, "
        "113 kilometers away from home, over 3 times the usual spending ratio, on an international transaction."
    )
    y += 7

    y = compact_click_say(
        p, y, "2",
        "Explain the Score & Red / Blue Shapley Chart",
        "Point at the score (0.7847 - Alert Flagged), then the longest RED bars, then the BLUE bar.",
        "The model scored this 0.7847, well above the cutoff, so it raises an alert. Look at the explanation: "
        "RED bars push fraud risk UP - the biggest clues are high distance, 3.2x usual amount, 1 AM night-time, "
        "and international use. BLUE bars pull risk DOWN - here, using a known device slightly reduces risk."
    )
    y += 7

    y = compact_click_say(
        p, y, "3",
        "Point at the Exact Math Equation Line",
        "Point at the bottom line under the chart: base + sum = output, additivity error.",
        "Notice this line: base value plus the sum of all 8 Shapley bars equals the exact model output, "
        "with floating-point error around 10 to the minus 16. That proves the explanation is faithful, not a guess."
    )
    y += 7

    y = compact_click_say(
        p, y, "4",
        "Show the Counterfactual ('What-If') Check",
        "Read the Counterfactual Check box, then click 'Apply to form' to see the bars update live.",
        "We also answer 'what if it were a domestic payment on a known device?' When I click Apply to form, "
        "the score drops slightly - yet it is STILL flagged because the distance, night hour, and spending ratio "
        "are still unusual. So the alert does not depend on just one clue."
    )
    y += 7

    y = compact_click_say(
        p, y, "5",
        "Log a Human Decision",
        "Select 'Escalate Review', type 'Check if customer is travelling', and click 'Save Decision'.",
        "Finally, because explanations are clues to verify and not proof, the analyst records their decision here "
        "so it is saved for audit and feedback."
    )

    # =========================================================================
    # PAGE 5: PART 3 - TRANSACTIONS, VERIFY & CLOSING (2:30 - 3:30)
    # =========================================================================
    p = pdf.new_page()
    add_script_chrome(p, 5, total_pages, "Part 4: Verify & Closing (2:30 - 3:30)")
    y = heading(
        p, 58, "MINUTE 2:30 - 3:30", "Live Demo Part 3: Verify & Finish Strong",
        "Wrap up cleanly in 60 seconds by showing the transaction table, your saved log, "
        "the 5 automated tests, and one confident closing sentence."
    )

    y = compact_click_say(
        p, y, "1",
        "Briefly Show Transactions & Decision Log",
        "Click 'Transactions', switch filter to 'False Alarms', then click 'Decision Log'.",
        "Analysts can browse all 12,000 test payments sorted highest-risk first, filter by false alarms or "
        "missed fraud, and click any row to inspect it. In Decision Log, every saved review is logged with "
        "timestamp and can be exported as CSV."
    )
    y += 12

    y = compact_click_say(
        p, y, "2",
        "Run the 5 Automated Verification Tests",
        "Click 'Verification' in the sidebar, then click 'Run Verification Tests' and show '5 of 5 checks passed'.",
        "Here we run all 5 tests from Chapter 6 of our report live against the Python engine: "
        "stratified fraud rate check, exact Shapley additivity, repeatability (maximum difference zero), "
        "high-risk alert detection, and input validation rejecting incomplete 5-feature payloads."
    )
    y += 12

    y = compact_click_say(
        p, y, "3",
        "Mention Report & Ethics Tab",
        "Click 'Report & Ethics' and point at the architecture diagram and PDF download buttons.",
        "Finally, our Report & Ethics tab keeps the system diagram, the exact Shapley formula, the comparison "
        "with our original offline scikit-learn report numbers, and ethical notes about bias, privacy, and over-trust."
    )
    y += 14

    draw_fit_image(p, "ImReview", img_review[0], img_review[1], MARGIN, y, CONTENT_W, 138, border=True)
    y += 150

    # Closing line box
    p.rounded_rect(MARGIN, y, CONTENT_W, 108, r=8, fill=GREEN_BG, stroke=(0.74, 0.89, 0.78))
    p.text(MARGIN + 16, y + 13, "SAY THIS TO END YOUR PRESENTATION (CLOSING LINE)", size=8.4, font="F2", color=GREEN)
    p.paragraph(
        MARGIN + 16, y + 30,
        '"To conclude, Explainable AI makes fraud alerts transparent, auditable, and easy for a human '
        'analyst to double-check. At the same time, an explanation does not by itself make a model more '
        'accurate - and since our dataset is synthetic, real bank deployment would need real anonymized '
        'data with time-based splits. Thank you ma\'am / sir, I am happy to take any questions!"',
        CONTENT_W - 32, size=9.2, leading=13.5, color=INK
    )

    # =========================================================================
    # PAGE 6: TOP 8 VIVA QUESTIONS & READY-MADE ANSWERS
    # =========================================================================
    p = pdf.new_page()
    add_script_chrome(p, 6, total_pages, "Top 8 Viva Questions & Answers")
    y = heading(
        p, 58, "BE READY FOR QUESTIONS", "Top 8 Teacher Questions & Simple Answers",
        "Teachers and examiners usually ask these exact questions. Keep your answers short, "
        "honest, and calm - 2 simple sentences are always better than a long lecture."
    )

    qas = [
        (
            "Q1. Why did you use Explainable AI instead of normal Machine Learning?",
            "Normal models only output a score with no reason. In banking, analysts must verify alerts "
            "before blocking customers, audit errors, and explain decisions - so XAI makes the model reviewable."
        ),
        (
            "Q2. Why did you choose SHAP instead of LIME?",
            "LIME uses random nearby samples, so its explanation can slightly change every time you run it. "
            "Exact SHAP checks all 256 combinations deterministically and always adds up to the exact model output."
        ),
        (
            "Q3. Why is Accuracy 98%, yet Precision and Recall are around 0.20 - 0.35?",
            "Fraud is only 1.53% of all payments, so guessing 'not fraud' every time already gives 98.5% accuracy. "
            "Modest Precision and Recall honestly show how hard rare-event fraud detection really is."
        ),
        (
            "Q4. Which model did you select and how?",
            "We trained Logistic Regression, Random Forest, and Gradient Boosting, and selected Gradient Boosting "
            "using validation PR-AUC. Choosing on validation avoids cheating on the held-out test set."
        ),
        (
            "Q5. What is a Shapley value in plain words?",
            "It comes from game theory and measures each feature's fair share of the prediction. "
            "In our chart, positive values (red) push fraud risk up and negative values (blue) pull risk down."
        ),
        (
            "Q6. What is the difference between the offline report numbers and live web numbers?",
            "The offline report used scikit-learn's HistGradientBoostingClassifier. Our live web app runs pure "
            "Python 3.11 with zero external ML libraries, so exact scores differ slightly while passing all 5 checks."
        ),
        (
            "Q7. What is a counterfactual check?",
            "It asks 'what would change if specific clues were different?' Here we set new_device=0 and foreign=0 "
            "to test whether the alert depends only on those two flags or on the full combination."
        ),
        (
            "Q8. Can banks use this exact prototype right now?",
            "No - it is an educational prototype using synthetic data without personal IDs. A real bank system "
            "would need anonymized real transactions, time-based splits, calibrated probabilities, and TreeSHAP."
        ),
    ]

    for q, a in qas:
        a_lines = wrap_text(a, CONTENT_W - 28, 8.6, bold=False)
        ch = 25 + len(a_lines) * 12.2 + 10
        p.rounded_rect(MARGIN, y, CONTENT_W, ch, r=6, fill=WHITE, stroke=BORDER)
        p.text(MARGIN + 14, y + 10, q, size=9.2, font="F2", color=NAVY)
        cy = y + 25
        for ln in a_lines:
            p.text(MARGIN + 14, cy, ln, size=8.6, color=SECONDARY)
            cy += 12.2
        y += ch + 8

    # =========================================================================
    # PAGE 7: 1-PAGE PRINTABLE POCKET CHEAT SHEET
    # =========================================================================
    p = pdf.new_page()
    add_script_chrome(p, 7, total_pages, "1-Page Pocket Cheat Sheet")
    y = heading(
        p, 58, "PRINT JUST THIS PAGE!", "One-Page Viva Pocket Cheat Sheet",
        "Keep this single page next to your laptop or on your phone during the presentation."
    )

    # 6 key numbers grid
    p.text(MARGIN, y, "6 Numbers to Remember", size=11.0, font="F2", color=INK)
    y += 18
    nums = [
        ("40,000", "Total synthetic\ntransactions"),
        ("1.53%", "Fraud rate\n(613 frauds)"),
        ("3 Models", "LR, Random Forest,\nGradient Boosting"),
        ("8 Clues", "No personal IDs\nor card numbers"),
        ("256", "Exact Shapley\nfeature subsets"),
        ("5 / 5", "Verification tests\npassing live"),
    ]
    nw = (CONTENT_W - 16) / 3
    for i, (big, sub) in enumerate(nums):
        nx = MARGIN + (i % 3) * (nw + 8)
        ny = y + (i // 3) * 68
        p.rounded_rect(nx, ny, nw, 60, r=6, fill=PANEL_BG, stroke=BORDER)
        p.text(nx + nw / 2, ny + 12, big, size=18, font="F2", color=NAVY, align="center")
        sub_lines = sub.split("\n")
        p.text(nx + nw / 2, ny + 36, sub_lines[0], size=7.9, color=SECONDARY, align="center")
        p.text(nx + nw / 2, ny + 46, sub_lines[1], size=7.9, color=SECONDARY, align="center")
    y += 140

    # 5-step click order checklist
    p.text(MARGIN, y, "Exact Click Order Checklist (Do Not Skip!)", size=11.0, font="F2", color=INK)
    y += 16
    checklist = [
        "[  ]  1. Start on Overview  ->  Point at 1.53% fraud rate & say why accuracy misleads.",
        "[  ]  2. Drag Threshold Slider  ->  Left (more caught, more false alarms) -> Right -> Val optimal.",
        "[  ]  3. Click Score & Explain  ->  Pick 'Report Fig. 7.3 Flagged Case' -> Point at RED vs BLUE bars.",
        "[  ]  4. Click 'Apply to form' (Counterfactual)  ->  Save decision -> Peek at Decision Log CSV button.",
        "[  ]  5. Click Verification  ->  Click 'Run Verification Tests'  ->  Show 5/5 Pass & conclude!",
    ]
    p.rounded_rect(MARGIN, y, CONTENT_W, 120, r=7, fill=WHITE, stroke=BORDER)
    cy = y + 12
    for item in checklist:
        p.text(MARGIN + 16, cy, item, size=9.0, font="F2", color=INK)
        cy += 21
    y += 136

    # Ultra-short 5-word dictionary
    p.text(MARGIN, y, "One-Line Cheat Meanings", size=11.0, font="F2", color=INK)
    y += 16
    p.rect(MARGIN, y, CONTENT_W, 22, fill=NAVY)
    p.text(MARGIN + 12, y + 6, "Word", size=8.6, font="F2", color=WHITE)
    p.text(MARGIN + 155, y + 6, "Say It In Simple Words", size=8.6, font="F2", color=WHITE)
    y += 22
    words = [
        ("RED Bar (+phi)", "This clue pushed the fraud risk UP."),
        ("BLUE Bar (-phi)", "This clue pushed the fraud risk DOWN."),
        ("Threshold (Cutoff)", "Score line where the AI raises an alert for review."),
        ("False Alarm", "An honest customer flagged by mistake."),
        ("Counterfactual", "'What-if' test: changing clues to see if the alert changes."),
        ("PR-AUC", "Best score to judge rare-event models like fraud."),
    ]
    for i, (w, m) in enumerate(words):
        bg = WHITE if i % 2 == 0 else SOFT_BG
        p.rect(MARGIN, y, CONTENT_W, 24, fill=bg, stroke=BORDER, line_width=0.5)
        color_w = RISK if "RED" in w else (SAFE if "BLUE" in w else NAVY)
        p.text(MARGIN + 12, y + 7, w, size=8.6, font="F2", color=color_w)
        p.text(MARGIN + 155, y + 7, m, size=8.6, color=INK)
        y += 24

    y += 16
    # Remember closing reminder
    p.rounded_rect(MARGIN, y, CONTENT_W, 64, r=7, fill=AMBER_BG, stroke=(0.93, 0.84, 0.65))
    p.text(MARGIN + 16, y + 10, "Golden Sentence (If You Blank Out, Just Say This!)", size=9.0, font="F2", color=AMBER)
    p.paragraph(
        MARGIN + 16, y + 26,
        '"Our project turns a black-box fraud score into a clear checklist of red and blue reasons '
        'so a human analyst can verify every alert fairly before blocking a customer."',
        CONTENT_W - 32, size=9.2, leading=13.0, color=INK
    )

    y += 78
    p.line(MARGIN, y, PAGE_W - MARGIN, y, color=BORDER)
    p.text(MARGIN, y + 10, "Anusha BN (4RA25IS400)  -  Prarthana KM (4RA24IS029)  -  Pruthvi (4RA24IS033)  -  Sanjana CM (4RA24IS039)", size=8.0, font="F2", color=SECONDARY)
    p.text(MARGIN, y + 24, "Guide: Mrs. Deepa R  |  Dept. of ISE, Rajeev Institute of Technology, Hassan (VTU, 2026-27)", size=7.9, color=MUTED)

    out_path = "public/assets/XAI_Fraud_Detection_Teacher_Demo_Script.pdf"
    pdf.write(out_path)
    return out_path


if __name__ == "__main__":
    path = build_demo_pdf()
    print(f"Generated {path} ({os.path.getsize(path) / 1024:.1f} KB)")

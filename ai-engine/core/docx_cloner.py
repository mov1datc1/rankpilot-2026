"""
v19.0: Clone-and-Replace DOCX Generator
========================================
Instead of rebuilding the DOCX from scratch (which loses formatting),
this module CLONES the original DOCX and only replaces the cells
that the AI pipeline has enhanced:

  - B10 (or B7): Department narrative → enhanced_b7
  - D2/E2: Matter summaries → optimized_text per matter

Everything else (colors, bold, numbering, diversity sections, C2 feedback,
client lists, logos, etc.) is preserved EXACTLY as the firm submitted.

Architecture:
  1. Read the original DOCX with python-docx
  2. Walk all tables and identify section markers (B10, D2, E2, etc.)
  3. Match each E2/D2 to its corresponding matter via E1/D1 client name
  4. Replace ONLY the content paragraphs (not the label cells)
  5. Save as new DOCX

Usage:
  from core.docx_cloner import clone_and_replace
  docx_bytes = clone_and_replace(
      original_path="/tmp/uploads/original.docx",
      enhanced_b7="AI-enhanced department narrative...",
      enhanced_matters=[
          {"client": "Grupo Hermes", "optimized_text": "..."},
          {"client": "MEGA DIRECT", "optimized_text": "..."},
      ]
  )
"""







# =====================================================
# SECTION DETECTION HEURISTICS
# =====================================================











def _is_placeholder_client(text: str) -> bool:
    """Check if cell text is a Chambers form instruction rather than a client name."""
    if not text:
        return True
    t = text.lower().strip()
    return any(p in t for p in [
        "this will be publishable",
        "if you cannot reveal",
        "give a general description",
        "for ranking purposes only",
        "name of client",
    ])






# =====================================================
# CELL CONTENT REPLACEMENT
# =====================================================







# =====================================================
# TABLE STRUCTURE ANALYSIS
# =====================================================







# =====================================================
# MAIN CLONE-AND-REPLACE FUNCTION
# =====================================================




from bs4 import BeautifulSoup
from typing import Dict, Any, List

def analyze_page_dom(html_content: str, base_url: str) -> Dict[str, Any]:
    """
    Parse HTML DOM structure, calculate element inventories, and run basic accessibility checks.
    """
    if not html_content:
        return {
            "element_counts": {
                "links": 0, "buttons": 0, "forms": 0, "inputs": 0,
                "images": 0, "h1_headings": 0, "h2_headings": 0
            },
            "findings": [{
                "category": "PAGE_STRUCTURE",
                "severity": "WARNING",
                "title": "Empty Page Content",
                "description": "The response HTML body is empty or could not be parsed.",
                "evidence": "0 bytes parsed",
                "expected": "Valid HTML document structure",
                "actual": "Empty body",
                "recommendation": "Verify dynamic client-side rendering or backend HTML template rendering."
            }],
            "page_title": "",
            "forms_metadata": [],
            "discovered_links": [],
            "discovered_resources": []
        }

    soup = BeautifulSoup(html_content, "html.parser")
    findings: List[Dict[str, Any]] = []

    # 1. Page Title Check
    title_tag = soup.find("title")
    page_title = title_tag.get_text().strip() if title_tag else ""
    if page_title:
        findings.append({
            "category": "PAGE_STRUCTURE",
            "severity": "PASS",
            "title": f"Page Title Defined ('{page_title[:40]}...')",
            "description": f"Page title is set and has length {len(page_title)} characters.",
            "evidence": f"<title>{page_title}</title>",
            "expected": "Descriptive page title (10 - 70 characters)",
            "actual": page_title,
            "recommendation": "Title is descriptive and SEO-ready."
        })
    else:
        findings.append({
            "category": "PAGE_STRUCTURE",
            "severity": "WARNING",
            "title": "Missing Page Title (<title>)",
            "description": "The HTML document has no <title> element or title is blank.",
            "evidence": "<title> tag missing or empty",
            "expected": "A descriptive <title> in <head>",
            "actual": "No title found",
            "recommendation": "Add a unique and descriptive <title> tag for user navigation and SEO."
        })

    # 2. Viewport Meta Tag (Responsive Design Signal)
    viewport = soup.find("meta", attrs={"name": "viewport"})
    if viewport:
        findings.append({
            "category": "PAGE_STRUCTURE",
            "severity": "PASS",
            "title": "Mobile Viewport Meta Tag Present",
            "description": "Page includes viewport configuration for responsive rendering.",
            "evidence": str(viewport)[:100],
            "expected": "meta name='viewport' content='width=device-width, initial-scale=1'",
            "actual": viewport.get("content", ""),
            "recommendation": "Responsive viewport is configured."
        })
    else:
        findings.append({
            "category": "PAGE_STRUCTURE",
            "severity": "INFO",
            "title": "Missing Mobile Viewport Meta Tag",
            "description": "No <meta name='viewport'> tag detected. Mobile devices may default to desktop layout scaling.",
            "evidence": "No meta viewport found in <head>",
            "expected": "<meta name='viewport' content='width=device-width, initial-scale=1.0'>",
            "actual": "Missing",
            "recommendation": "Add viewport meta tag to support mobile and responsive browsers."
        })

    # 3. Heading Structure Analysis
    h1_tags = soup.find_all("h1")
    h2_tags = soup.find_all("h2")
    h3_tags = soup.find_all("h3")
    h1_count = len(h1_tags)

    if h1_count == 1:
        findings.append({
            "category": "PAGE_STRUCTURE",
            "severity": "PASS",
            "title": "Optimal H1 Heading Structure (1 H1)",
            "description": f"Found exactly 1 primary heading: '{h1_tags[0].get_text().strip()[:50]}'.",
            "evidence": f"<h1>{h1_tags[0].get_text().strip()[:50]}</h1>",
            "expected": "1 primary <h1> per document",
            "actual": "1 <h1> found",
            "recommendation": "Heading hierarchy is well structured."
        })
    elif h1_count == 0:
        findings.append({
            "category": "ACCESSIBILITY",
            "severity": "WARNING",
            "title": "Missing Primary H1 Heading",
            "description": "No <h1> element was found in the page body.",
            "evidence": "0 <h1> tags found in DOM",
            "expected": "1 primary <h1> heading defining page context",
            "actual": "0 <h1> headings",
            "recommendation": "Provide a single <h1> heading describing the primary topic of the page for screen readers."
        })
    else:
        findings.append({
            "category": "PAGE_STRUCTURE",
            "severity": "INFO",
            "title": f"Multiple H1 Headings Detected ({h1_count} H1s)",
            "description": f"Found {h1_count} separate <h1> tags on the same page.",
            "evidence": f"{h1_count} <h1> tags discovered",
            "expected": "Typically 1 top-level <h1> per document",
            "actual": f"{h1_count} <h1> elements",
            "recommendation": "Consider consolidating to one primary <h1> and using <h2>/<h3> for subsections."
        })

    # 4. Basic Accessibility Signals: HTML Lang Attribute
    html_tag = soup.find("html")
    has_lang = html_tag and html_tag.get("lang")
    if has_lang:
        findings.append({
            "category": "ACCESSIBILITY",
            "severity": "PASS",
            "title": f"Document Language Declared (lang='{html_tag.get('lang')}')",
            "description": "The <html> element declares a valid language attribute for accessibility engines.",
            "evidence": f"<html lang='{html_tag.get('lang')}'>",
            "expected": "lang attribute on <html> element",
            "actual": html_tag.get("lang"),
            "recommendation": "Language specification is correct."
        })
    else:
        findings.append({
            "category": "ACCESSIBILITY",
            "severity": "WARNING",
            "title": "Missing <html> lang Attribute",
            "description": "Screen readers cannot determine the natural language of the document without a lang attribute.",
            "evidence": "<html> tag has no lang attribute",
            "expected": "<html lang='en'>",
            "actual": "No lang attribute",
            "recommendation": "Add a lang attribute to the root <html> tag (e.g. lang='en')."
        })

    # 5. Basic Accessibility Signals: Image Alt Attributes
    images = soup.find_all("img")
    missing_alt_images = []
    for img in images:
        src = img.get("src", "")
        alt = img.get("alt")
        if alt is None:  # alt attribute completely missing
            missing_alt_images.append(src or "inline image")

    if missing_alt_images:
        findings.append({
            "category": "ACCESSIBILITY",
            "severity": "WARNING",
            "title": f"Images Missing alt Attribute ({len(missing_alt_images)} of {len(images)})",
            "description": f"Found {len(missing_alt_images)} image(s) without an alt attribute.",
            "evidence": f"Examples: {', '.join(missing_alt_images[:3])}",
            "expected": "All <img> elements must have an alt attribute (alt='' for decorative)",
            "actual": f"{len(missing_alt_images)} missing alt",
            "recommendation": "Add meaningful alt descriptions to informative images, or alt='' for purely decorative images."
        })
    elif images:
        findings.append({
            "category": "ACCESSIBILITY",
            "severity": "PASS",
            "title": f"Image Alt Attributes Present ({len(images)} Images)",
            "description": "All discovered <img> tags have an alt attribute declared.",
            "evidence": f"{len(images)} images verified",
            "expected": "100% alt attribute coverage",
            "actual": "100% alt attribute coverage",
            "recommendation": "Maintain accessible image practices."
        })

    # 6. Basic Accessibility Signals: Unlabeled Form Inputs
    inputs = soup.find_all(["input", "textarea", "select"])
    unlabeled_inputs = 0
    forms_metadata = []

    for inp in inputs:
        inp_type = inp.get("type", "text").lower()
        if inp_type in ["hidden", "submit", "button", "image", "reset"]:
            continue
        
        inp_id = inp.get("id")
        has_aria = inp.get("aria-label") or inp.get("aria-labelledby") or inp.get("placeholder")
        has_associated_label = False
        if inp_id:
            label = soup.find("label", attrs={"for": inp_id})
            if label:
                has_associated_label = True
        
        # Check if wrapped in <label>
        if inp.find_parent("label"):
            has_associated_label = True

        if not has_associated_label and not has_aria:
            unlabeled_inputs += 1

    if unlabeled_inputs > 0:
        findings.append({
            "category": "ACCESSIBILITY",
            "severity": "WARNING",
            "title": f"Form Inputs Missing Explicit Labels ({unlabeled_inputs})",
            "description": f"Discovered {unlabeled_inputs} input control(s) without associated <label> or aria-label.",
            "evidence": f"{unlabeled_inputs} unlabeled interactive inputs",
            "expected": "Every input has <label for='...'> or aria-label",
            "actual": f"{unlabeled_inputs} inputs lacking accessible label",
            "recommendation": "Ensure all form controls have explicitly paired <label> elements or aria-label attributes."
        })

    # 7. Form Inventory & Structure
    forms = soup.find_all("form")
    for idx, form in enumerate(forms):
        form_inputs = form.find_all(["input", "select", "textarea"])
        input_details = []
        for fi in form_inputs:
            input_details.append({
                "tag": fi.name,
                "type": fi.get("type", "text"),
                "name": fi.get("name", ""),
                "id": fi.get("id", ""),
                "required": fi.has_attr("required")
            })
        
        forms_metadata.append({
            "form_index": idx + 1,
            "action": form.get("action", ""),
            "method": form.get("method", "GET").upper(),
            "inputs_count": len(form_inputs),
            "inputs": input_details
        })

    # Collect discovered links and resources
    links = soup.find_all("a", href=True)
    discovered_links = [a["href"].strip() for a in links if a["href"].strip()]
    
    scripts = [s.get("src") for s in soup.find_all("script") if s.get("src")]
    styles = [l.get("href") for l in soup.find_all("link", rel=lambda r: r and "stylesheet" in r) if l.get("href")]
    img_srcs = [i.get("src") for i in soup.find_all("img") if i.get("src")]
    discovered_resources = list(set(scripts + styles + img_srcs))

    buttons = soup.find_all("button")

    element_counts = {
        "links": len(links),
        "buttons": len(buttons),
        "forms": len(forms),
        "inputs": len(inputs),
        "images": len(images),
        "h1_headings": h1_count,
        "h2_headings": len(h2_tags)
    }

    return {
        "element_counts": element_counts,
        "findings": findings,
        "page_title": page_title,
        "forms_metadata": forms_metadata,
        "discovered_links": discovered_links,
        "discovered_resources": discovered_resources
    }

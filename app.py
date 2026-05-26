import os
import json
import streamlit as st
import anthropic
import pandas as pd
from datetime import datetime

st.set_page_config(
    page_title="Technical Submittal Generator",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
    .main-header { font-size: 2rem; font-weight: 700; color: #1a1a2e; margin-bottom: 0.2rem; }
    .sub-header { color: #6b7280; font-size: 1rem; margin-bottom: 2rem; }
    .submittal-header {
        background: #1a1a2e; color: white; padding: 1.5rem 2rem;
        border-radius: 8px 8px 0 0; margin-bottom: 0;
    }
    .submittal-section {
        border: 1px solid #e2e8f0; border-top: none;
        padding: 1.25rem 2rem; background: white;
    }
    .submittal-section:last-child { border-radius: 0 0 8px 8px; }
    .section-title {
        font-size: 0.75rem; font-weight: 700; text-transform: uppercase;
        letter-spacing: 0.08em; color: #6b7280; margin-bottom: 0.5rem;
        padding-bottom: 0.3rem; border-bottom: 2px solid #e2e8f0;
    }
    .spec-row {
        display: flex; justify-content: space-between;
        padding: 0.3rem 0; border-bottom: 1px solid #f1f5f9; font-size: 0.9rem;
    }
    .spec-label { color: #6b7280; }
    .spec-value { font-weight: 600; color: #1a1a2e; }
    .cert-badge {
        display: inline-block; background: #dcfce7; color: #15803d;
        padding: 0.15rem 0.6rem; border-radius: 4px; font-size: 0.78rem;
        font-weight: 600; margin: 0.15rem;
    }
    .card { background:#f8fafc; border:1px solid #e2e8f0; border-radius:10px; padding:1.25rem 1.5rem; }
    .queue-row { padding: 0.6rem 0; border-bottom: 1px solid #f1f5f9; }
</style>
""", unsafe_allow_html=True)

COMPANY_INFO = {
    "name": "Gulf Construction Supply Co.",
    "address": "Dubai Investment Park, Dubai, UAE",
    "contact": "technical@gulfcsupply.ae",
    "phone": "+971 4 XXX XXXX",
    "prepared_by": "Technical Documentation Team",
}

EXAMPLES = {
    "Fire-Rated Steel Door": (
        "Product: FireGuard Plus Steel Door FD-90\n"
        "Category: Fire-Rated Doors and Frames\n"
        "Description: Heavy-duty steel fire door with 90-minute fire resistance rating. "
        "Designed for commercial and industrial applications requiring passive fire protection.\n"
        "Key Specifications:\n"
        "- Material: 1.5mm cold-rolled steel, hot-dip galvanized\n"
        "- Fire Rating: 90 minutes (FD90) per BS 476 Part 22\n"
        "- Size: 900mm x 2100mm (standard), custom available\n"
        "- Core: Honeycomb steel with mineral wool insulation\n"
        "- Hardware: Stainless steel hinges (Grade 316), concealed closer\n"
        "- Finish: Powder coated RAL 7035 (Light Grey), other RAL colors available\n"
        "- Weight: 42 kg (standard size)\n"
        "Certifications: CE Marking, BS EN 1634-1, UL Listed 10C, Dubai Civil Defence Approved\n"
        "Standards: BS 476, NFPA 80, EN 13501-2\n"
        "Warranty: 10 years on door leaf, 2 years on hardware"
    ),
    "HVAC Unit (AHU-5000)": (
        "Product: ComfortZone AHU-5000 Air Handling Unit\n"
        "Category: HVAC -- Air Handling Units\n"
        "Description: Modular air handling unit designed for commercial buildings in high-temperature climates. "
        "Energy-efficient EC fan motors with variable speed drive.\n"
        "Key Specifications:\n"
        "- Airflow Capacity: 5,000 m3/hr (standard), 2,000-12,000 m3/hr range\n"
        "- Cooling Coil: 6-row copper coil, aluminum fins, chilled water\n"
        "- Fan Type: Backward-curved centrifugal, EC motor\n"
        "- Motor Power: 5.5 kW (400V/3ph/50Hz)\n"
        "- Filter: G4 + F7 bag filter combination\n"
        "- Casing: Double-skin galvanized steel, 50mm PU foam insulation\n"
        "- Operating Temperature: -10C to +50C ambient\n"
        "- Efficiency: ESP 400 Pa at rated airflow\n"
        "Certifications: CE, Eurovent Certified, AHRI Certified, Dubai Municipality Approved\n"
        "Standards: EN 1886, ISO 16890, ASHRAE 62.1\n"
        "Warranty: 2 years parts, 1 year labor"
    ),
    "Structural Steel Beam (W12x96)": (
        "Product: HiSteel W12x96 Wide Flange Structural Beam\n"
        "Category: Structural Steel -- Wide Flange Beams\n"
        "Description: Hot-rolled wide flange structural steel beam for commercial and industrial construction. "
        "Manufactured to ASTM A992 specification for optimal strength and ductility.\n"
        "Key Specifications:\n"
        "- Designation: W12x96 (Imperial) / W305x143 (Metric)\n"
        "- Depth: 12.71 inches (322.8mm)\n"
        "- Flange Width: 12.16 inches (308.9mm)\n"
        "- Web Thickness: 0.55 inches (14mm)\n"
        "- Flange Thickness: 0.90 inches (22.9mm)\n"
        "- Weight: 96 lbs/ft (142.9 kg/m)\n"
        "- Yield Strength: 50 ksi (345 MPa) minimum\n"
        "- Tensile Strength: 65 ksi (448 MPa) minimum\n"
        "- Grade: A992 Grade 50\n"
        "- Section Modulus (Sx): 131 in3\n"
        "- Moment of Inertia (Ix): 833 in4\n"
        "Certifications: Mill Test Certificate (MTC), CE Mark, ISO 9001 Manufacturer\n"
        "Standards: ASTM A992, EN 10025-2, BS 4-1\n"
        "Finish: Mill finish (hot-rolled scale), primer coat available"
    ),
}

SYSTEM_PROMPT = """You are a technical documentation specialist for a UAE-based construction materials supplier.
Extract and structure the product information to prepare a technical submittal document.

Return a valid JSON object with these exact keys:
- product_name: full product name and model
- product_category: category classification
- product_description: 2-3 sentence technical description
- specifications: object with key-value pairs (use metric units where applicable)
- certifications: list of certification names
- applicable_standards: list of standard codes
- warranty_info: warranty terms as a string
- compliance_notes: 1-2 sentences on compliance with UAE/GCC building codes
- recommended_applications: list of 2-4 recommended use cases

Respond with ONLY the JSON object, no markdown."""

def extract_specs(product_text: str) -> dict:
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        if "fire" in product_text.lower() or "fd-90" in product_text.lower():
            return {
                "product_name": "FireGuard Plus Steel Door FD-90",
                "product_category": "Fire-Rated Doors and Frames",
                "product_description": (
                    "Heavy-duty steel fire door providing 90-minute fire resistance for commercial and industrial applications. "
                    "Constructed from 1.5mm cold-rolled galvanized steel with mineral wool core insulation. "
                    "Compliant with Dubai Civil Defence requirements for passive fire protection systems."
                ),
                "specifications": {
                    "Material": "1.5mm cold-rolled steel, hot-dip galvanized",
                    "Fire Rating": "90 minutes (FD90) per BS 476 Part 22",
                    "Standard Size": "900mm x 2100mm",
                    "Core": "Honeycomb steel with mineral wool insulation",
                    "Hardware": "Stainless steel hinges Grade 316, concealed closer",
                    "Finish": "Powder coated RAL 7035",
                    "Weight": "42 kg (standard)",
                },
                "certifications": ["CE Marking", "UL Listed 10C", "Dubai Civil Defence Approved", "BS EN 1634-1"],
                "applicable_standards": ["BS 476 Part 22", "NFPA 80", "EN 13501-2"],
                "warranty_info": "10 years on door leaf, 2 years on hardware",
                "compliance_notes": (
                    "Product meets Dubai Civil Defence requirements for fire-rated door installations in commercial buildings. "
                    "Compliant with UAE Fire and Life Safety Code of Practice."
                ),
                "recommended_applications": [
                    "Commercial office stairwells and escape routes",
                    "Industrial plant rooms and electrical rooms",
                    "Residential apartment fire-rated corridors",
                    "Retail mall service corridors",
                ],
                "_demo_mode": True,
            }
        elif "ahu" in product_text.lower() or "hvac" in product_text.lower() or "airflow" in product_text.lower():
            return {
                "product_name": "ComfortZone AHU-5000 Air Handling Unit",
                "product_category": "HVAC -- Air Handling Units",
                "product_description": (
                    "Modular energy-efficient air handling unit designed for commercial buildings in high-temperature climates. "
                    "Features EC fan motors with variable speed drive for optimized energy consumption. "
                    "Double-skin insulated casing with PU foam ensures thermal efficiency in UAE ambient conditions."
                ),
                "specifications": {
                    "Airflow Capacity": "5,000 m3/hr (standard)",
                    "Airflow Range": "2,000 - 12,000 m3/hr",
                    "Cooling Coil": "6-row copper/aluminum, chilled water",
                    "Motor Power": "5.5 kW (400V/3ph/50Hz)",
                    "Filter Configuration": "G4 + F7 bag filter",
                    "Casing": "Double-skin galvanized steel, 50mm PU insulation",
                    "Operating Temperature": "-10C to +50C ambient",
                    "Static Pressure": "400 Pa at rated airflow",
                },
                "certifications": ["CE", "Eurovent Certified", "AHRI Certified", "Dubai Municipality Approved"],
                "applicable_standards": ["EN 1886", "ISO 16890", "ASHRAE 62.1"],
                "warranty_info": "2 years parts, 1 year labor",
                "compliance_notes": (
                    "Unit meets Dubai Municipality and UAE Energy Rationalization Program requirements for HVAC systems. "
                    "Eurovent certification confirms independent performance verification."
                ),
                "recommended_applications": [
                    "Commercial office buildings",
                    "Retail malls and hotels",
                    "Healthcare facilities",
                    "Light industrial facilities",
                ],
                "_demo_mode": True,
            }
        else:
            return {
                "product_name": "HiSteel W12x96 Wide Flange Structural Beam",
                "product_category": "Structural Steel -- Wide Flange Beams",
                "product_description": (
                    "Hot-rolled wide flange structural steel beam manufactured to ASTM A992 Grade 50 specification. "
                    "Optimized for seismic and high-wind applications with controlled yield-to-tensile ratio. "
                    "Mill test certificates (MTC) provided with each delivery batch."
                ),
                "specifications": {
                    "Designation": "W12x96 / W305x143",
                    "Overall Depth": "322.8mm",
                    "Flange Width": "308.9mm",
                    "Web Thickness": "14mm",
                    "Flange Thickness": "22.9mm",
                    "Unit Weight": "142.9 kg/m",
                    "Yield Strength": "345 MPa minimum",
                    "Tensile Strength": "448 MPa minimum",
                    "Section Modulus (Sx)": "2,147 cm3",
                    "Moment of Inertia (Ix)": "34,672 cm4",
                },
                "certifications": ["Mill Test Certificate (MTC)", "CE Mark", "ISO 9001 Manufacturer"],
                "applicable_standards": ["ASTM A992", "EN 10025-2", "BS 4-1"],
                "warranty_info": "Material properties guaranteed per MTC; defects claims within 30 days of delivery",
                "compliance_notes": (
                    "Material complies with UAE structural design standards and Dubai Building Code requirements. "
                    "Full traceability via heat number on Mill Test Certificate."
                ),
                "recommended_applications": [
                    "High-rise structural frames",
                    "Industrial warehouse structures",
                    "Bridge girders and transfer beams",
                    "Mezzanine and platform structures",
                ],
                "_demo_mode": True,
            }

    client = anthropic.Anthropic(api_key=api_key)
    msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1200,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"Extract and structure this product for a technical submittal:\n\n{product_text}"}],
    )
    raw = msg.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw)

BATCH_QUEUE = [
    {"Ref": "SUB-2026-0341", "Product": "FireGuard Plus Steel Door FD-90", "Project": "Al Barsha Office Tower", "Status": "Generated", "Pages": 94, "Date": "2026-05-26"},
    {"Ref": "SUB-2026-0340", "Product": "ComfortZone AHU-5000", "Project": "Dubai Healthcare City Block C", "Status": "Generated", "Pages": 88, "Date": "2026-05-25"},
    {"Ref": "SUB-2026-0339", "Product": "HiSteel W12x96 Beam", "Project": "Jebel Ali Industrial Zone", "Status": "Generated", "Pages": 76, "Date": "2026-05-25"},
    {"Ref": "SUB-2026-0338", "Product": "Rockwool Fire Slab 100mm", "Project": "DIFC Fit-Out, Level 12", "Status": "Generated", "Pages": 82, "Date": "2026-05-24"},
    {"Ref": "SUB-2026-0337", "Product": "Kone MonoSpace 500 Elevator", "Project": "Jumeirah Village Circle Tower", "Status": "Under Review", "Pages": 143, "Date": "2026-05-24"},
]

# ── UI ───────────────────────────────────────────────────────────────────────
st.markdown('<div class="main-header">Technical Submittal Generator</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-header">Claude extracts product specifications and generates structured technical submittals -- '
    'replacing manual Adobe Acrobat assembly for 3,000+ documents per year.</div>',
    unsafe_allow_html=True,
)

tab1, tab2, tab3, tab4 = st.tabs(["Product Input", "Extracted Specs", "Submittal Preview", "Batch Queue"])

# ── Tab 1: Input ─────────────────────────────────────────────────────────────
with tab1:
    st.subheader("Load Product Information")

    col_left, col_right = st.columns([1, 1], gap="large")
    with col_left:
        st.markdown("#### Use a pre-loaded example")
        selected = st.selectbox(
            "Choose a product:",
            ["(none)"] + list(EXAMPLES.keys()),
            key="product_select",
        )
        if selected != "(none)":
            if st.session_state.get("_last_product") != selected:
                st.session_state["product_text"] = EXAMPLES[selected]
                st.session_state["_last_product"] = selected
        else:
            if st.session_state.get("_last_product") is not None:
                st.session_state["product_text"] = ""
                st.session_state["_last_product"] = None

        st.markdown("#### Submittal metadata")
        project_name = st.text_input("Project name", value="Al Barsha Office Tower", key="project_name")
        submittal_ref = st.text_input("Submittal reference", value=f"SUB-2026-{datetime.today().strftime('%m%d')}", key="sub_ref")

    with col_right:
        st.markdown("#### Or paste product description")
        product_input = st.text_area(
            "Product specification or datasheet text:",
            height=280,
            key="product_text",
            placeholder="Paste product name, category, specs, certifications, standards...",
        )

    st.markdown("---")
    if product_input.strip():
        st.success(f"Product description loaded -- {len(product_input.split())} words. Click Extract.")
    else:
        st.info("Select a product example or paste a specification, then click Extract.")

    if st.button("Extract with Claude", type="primary", use_container_width=True, disabled=not product_input.strip()):
        with st.spinner("Extracting structured fields..."):
            try:
                result = extract_specs(product_input.strip())
                st.session_state["extracted"] = result
                st.session_state["project_meta"] = {
                    "project": project_name,
                    "ref": submittal_ref,
                    "date": datetime.today().strftime("%Y-%m-%d"),
                }
            except Exception as e:
                st.error(f"Extraction failed: {e}")
                st.session_state["extracted"] = None

# ── Tab 2: Extracted Specs ───────────────────────────────────────────────────
with tab2:
    st.subheader("Extracted Fields")
    extracted = st.session_state.get("extracted")

    if not extracted:
        st.warning("No extraction yet. Go to Product Input and click Extract.")
    else:
        if extracted.get("_demo_mode"):
            st.warning("Demo mode -- ANTHROPIC_API_KEY not set. Showing placeholder result.")

        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**Product Name:** `{extracted.get('product_name', '')}`")
            st.markdown(f"**Category:** `{extracted.get('product_category', '')}`")
        with col2:
            st.markdown(f"**Standards:** {', '.join(extracted.get('applicable_standards', []))}")
            st.markdown(f"**Warranty:** {extracted.get('warranty_info', '')}")

        st.markdown("#### Product Description")
        st.info(extracted.get("product_description", ""))

        st.markdown("#### Technical Specifications")
        specs = extracted.get("specifications", {})
        spec_df = pd.DataFrame([{"Parameter": k, "Value": v} for k, v in specs.items()])
        st.dataframe(spec_df, use_container_width=True, hide_index=True)

        st.markdown("#### Certifications")
        certs_html = " ".join([f'<span class="cert-badge">{c}</span>' for c in extracted.get("certifications", [])])
        st.markdown(certs_html, unsafe_allow_html=True)

        st.markdown("#### Compliance Notes")
        st.markdown(extracted.get("compliance_notes", ""))

        st.markdown("#### Recommended Applications")
        for app in extracted.get("recommended_applications", []):
            st.markdown(f"- {app}")

# ── Tab 3: Submittal Preview ─────────────────────────────────────────────────
with tab3:
    st.subheader("Submittal Document Preview")
    extracted = st.session_state.get("extracted")
    meta = st.session_state.get("project_meta", {"project": "Project Name", "ref": "SUB-2026-XXXX", "date": datetime.today().strftime("%Y-%m-%d")})

    if not extracted:
        st.warning("No extraction yet. Go to Product Input and click Extract.")
    else:
        st.markdown(
            f'<div class="submittal-header">'
            f'<div style="font-size:0.75rem;text-transform:uppercase;letter-spacing:0.08em;opacity:0.7;margin-bottom:0.5rem;">Technical Submittal</div>'
            f'<div style="font-size:1.4rem;font-weight:700;">{extracted.get("product_name", "")}</div>'
            f'<div style="font-size:0.9rem;opacity:0.8;margin-top:0.3rem;">{extracted.get("product_category", "")}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            f'<div class="submittal-section">'
            f'<div class="section-title">Project Information</div>'
            f'<div class="spec-row"><span class="spec-label">Project Name</span><span class="spec-value">{meta["project"]}</span></div>'
            f'<div class="spec-row"><span class="spec-label">Submittal Reference</span><span class="spec-value">{meta["ref"]}</span></div>'
            f'<div class="spec-row"><span class="spec-label">Date Submitted</span><span class="spec-value">{meta["date"]}</span></div>'
            f'<div class="spec-row"><span class="spec-label">Submitted By</span><span class="spec-value">{COMPANY_INFO["name"]}</span></div>'
            f'<div class="spec-row"><span class="spec-label">Contact</span><span class="spec-value">{COMPANY_INFO["contact"]}</span></div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            f'<div class="submittal-section">'
            f'<div class="section-title">Product Description</div>'
            f'<p style="font-size:0.9rem;color:#374151;">{extracted.get("product_description", "")}</p>'
            f'</div>',
            unsafe_allow_html=True,
        )

        specs_html = "".join([
            f'<div class="spec-row"><span class="spec-label">{k}</span><span class="spec-value">{v}</span></div>'
            for k, v in extracted.get("specifications", {}).items()
        ])
        st.markdown(
            f'<div class="submittal-section">'
            f'<div class="section-title">Technical Specifications</div>'
            f'{specs_html}'
            f'</div>',
            unsafe_allow_html=True,
        )

        certs_html = " ".join([f'<span class="cert-badge">{c}</span>' for c in extracted.get("certifications", [])])
        stds_html = " ".join([f'<span class="cert-badge" style="background:#dbeafe;color:#1d4ed8;">{s}</span>' for s in extracted.get("applicable_standards", [])])
        st.markdown(
            f'<div class="submittal-section">'
            f'<div class="section-title">Certifications</div>'
            f'<p>{certs_html}</p>'
            f'<div class="section-title" style="margin-top:0.75rem;">Applicable Standards</div>'
            f'<p>{stds_html}</p>'
            f'</div>',
            unsafe_allow_html=True,
        )

        apps_html = "".join([f'<li style="font-size:0.9rem;margin-bottom:0.3rem;">{a}</li>' for a in extracted.get("recommended_applications", [])])
        compliance = extracted.get("compliance_notes", "")
        warranty = extracted.get("warranty_info", "")
        st.markdown(
            f'<div class="submittal-section">'
            f'<div class="section-title">Recommended Applications</div>'
            f'<ul style="margin:0;padding-left:1.25rem;">{apps_html}</ul>'
            f'<div class="section-title" style="margin-top:0.75rem;">Compliance Statement</div>'
            f'<p style="font-size:0.9rem;color:#374151;">{compliance}</p>'
            f'<div class="section-title" style="margin-top:0.75rem;">Warranty</div>'
            f'<p style="font-size:0.9rem;color:#374151;">{warranty}</p>'
            f'</div>',
            unsafe_allow_html=True,
        )

        st.markdown("---")
        st.success("Submittal ready. In production, this is auto-exported as a PDF and filed to the project record.")

# ── Tab 4: Batch Queue ───────────────────────────────────────────────────────
with tab4:
    st.subheader("Batch Generation Queue")
    st.markdown(
        "Every submittal generated this week. In production, this processes 3,000+ submittals per year "
        "vs. manual assembly in Adobe Acrobat."
    )

    df = pd.DataFrame(BATCH_QUEUE)

    def color_status(val):
        return {
            "Generated": "background-color:#dcfce7;color:#15803d;",
            "Under Review": "background-color:#fef9c3;color:#b45309;",
            "Pending": "background-color:#f1f5f9;color:#6b7280;",
        }.get(val, "")

    styled = df.style.map(color_status, subset=["Status"])
    st.dataframe(styled, use_container_width=True, hide_index=True)

    st.markdown("---")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(
            '<div class="card"><div style="font-size:1.8rem;font-weight:700;">3,247</div>'
            '<div style="color:#6b7280;font-size:0.85rem;">Submittals/year (current)</div></div>',
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            '<div class="card"><div style="font-size:1.8rem;font-weight:700;">45 min</div>'
            '<div style="color:#6b7280;font-size:0.85rem;">Time per submittal (manual)</div></div>',
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            '<div class="card"><div style="font-size:1.8rem;font-weight:700;">90 sec</div>'
            '<div style="color:#16a34a;font-size:0.85rem;">Time per submittal (AI)</div></div>',
            unsafe_allow_html=True,
        )
    with col4:
        st.markdown(
            '<div class="card"><div style="font-size:1.8rem;font-weight:700;">2,430h</div>'
            '<div style="color:#16a34a;font-size:0.85rem;">Hours saved per year</div></div>',
            unsafe_allow_html=True,
        )

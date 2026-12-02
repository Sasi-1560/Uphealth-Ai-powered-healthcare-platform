#!/usr/bin/env python3
"""UpHealth AI-Powered Healthcare Platform — Streamlit App."""

import sys
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import pandas as pd
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from model_compat import load_compatible_joblib  # noqa: E402
from predict_health_risk import analyze_vital_signs  # noqa: E402
from services.medical_ai_service import MedicalAIService, get_medical_ai_service  # noqa: E402


HEALTH_RISK_INFO: Dict[str, Dict[str, Any]] = {
    "Low": {
        "description": "Low health risk - normal vital signs",
        "recommendations": [
            "Continue with regular health monitoring",
            "Maintain healthy lifestyle habits",
            "Schedule routine check-ups",
            "Stay hydrated and exercise regularly",
        ],
    },
    "Medium": {
        "description": "Moderate health risk - some vital signs outside normal range",
        "recommendations": [
            "Monitor symptoms closely",
            "Consider lifestyle modifications",
            "Schedule follow-up with healthcare provider",
            "Avoid known risk factors",
        ],
    },
    "High": {
        "description": "High health risk - multiple vital signs concerning",
        "recommendations": [
            "Seek immediate medical attention",
            "Monitor symptoms continuously",
            "Avoid strenuous activities",
            "Follow up with healthcare provider urgently",
        ],
    },
    "Normal": {
        "description": "Normal health status",
        "recommendations": [
            "Continue with regular health monitoring",
            "Maintain current healthy habits",
            "Schedule routine check-ups",
            "Stay active and eat well",
        ],
    },
}

MIGRAINE_TYPES: Dict[str, Dict[str, Any]] = {
    "Typical aura with migraine": {
        "description": "Migraine with visual, sensory, or speech symptoms that develop gradually",
        "risk_level": "Medium",
        "recommendations": [
            "Avoid known triggers (stress, certain foods, bright lights)",
            "Keep a migraine diary to identify patterns",
            "Consider preventive medications if attacks are frequent",
            "Practice relaxation techniques and stress management",
        ],
    },
    "Migraine without aura": {
        "description": "Migraine headache without warning symptoms",
        "risk_level": "Low to Medium",
        "recommendations": [
            "Identify and avoid personal triggers",
            "Maintain regular sleep and meal schedules",
            "Stay hydrated and exercise regularly",
            "Consider over-the-counter pain relievers for mild attacks",
        ],
    },
    "Basilar-type aura": {
        "description": "Migraine with brainstem symptoms like dizziness and visual disturbances",
        "risk_level": "High",
        "recommendations": [
            "Seek immediate medical attention for severe symptoms",
            "Avoid activities that could be dangerous during attacks",
            "Consider preventive medications",
            "Regular follow-up with a neurologist",
        ],
    },
    "Sporadic hemiplegic migraine": {
        "description": "Rare migraine with temporary paralysis or weakness on one side",
        "risk_level": "High",
        "recommendations": [
            "Seek immediate medical attention during attacks",
            "Avoid known triggers strictly",
            "Require specialist neurological care",
            "Consider genetic counseling",
        ],
    },
    "Familial hemiplegic migraine": {
        "description": "Inherited migraine with temporary paralysis (genetic form)",
        "risk_level": "High",
        "recommendations": [
            "Genetic counseling recommended",
            "Avoid specific triggers (certain medications, stress)",
            "Regular neurological monitoring",
            "Family screening may be advised",
        ],
    },
    "Other": {
        "description": "Other migraine type not fitting standard categories",
        "risk_level": "Medium",
        "recommendations": [
            "Consult with a headache specialist",
            "Detailed symptom tracking needed",
            "Consider comprehensive neurological evaluation",
            "Personalized treatment approach required",
        ],
    },
    "Typical aura without migraine": {
        "description": "Aura symptoms without the headache phase",
        "risk_level": "Low to Medium",
        "recommendations": [
            "Monitor for development of headache phase",
            "Track aura triggers and patterns",
            "Consider preventive measures if frequent",
            "Rule out other neurological conditions",
        ],
    },
}

MIGRAINE_FALLBACK_MAP: Dict[int, str] = {
    0: "Basilar-type aura",
    1: "Familial hemiplegic migraine",
    2: "Migraine without aura",
    3: "Other",
    4: "Sporadic hemiplegic migraine",
    5: "Typical aura with migraine",
    6: "Typical aura without migraine",
}

CONSCIOUSNESS_LABELS: Dict[str, str] = {
    "A": "A - Alert",
    "C": "C - Confusion",
    "V": "V - Voice responsive",
    "P": "P - Pain responsive",
    "U": "U - Unresponsive",
}


def _extract_model_and_encoder(loaded: Any) -> Tuple[Any, Optional[Any]]:
    """Extract an estimator/pipeline and optional label encoder from a loaded joblib artifact."""
    if not isinstance(loaded, dict):
        return loaded, None
    encoder = loaded.get("label_encoder")
    for key in ("pipeline", "model", "classifier"):
        if key in loaded:
            return loaded[key], encoder
    for value in loaded.values():
        if hasattr(value, "predict"):
            return value, encoder
    raise ValueError("No valid estimator found in loaded model artifact.")


@st.cache_resource
def load_health_risk_pipeline() -> Tuple[Any, Optional[Any]]:
    """Load and cache the health risk prediction model."""
    model_path = BACKEND_DIR / "models" / "health_risk_rf_smote (1).joblib"
    return _extract_model_and_encoder(load_compatible_joblib(model_path))


@st.cache_resource
def load_migraine_pipeline() -> Tuple[Any, Optional[Any]]:
    """Load and cache the migraine classification model."""
    model_path = BACKEND_DIR / "models" / "migraine_type_model.joblib"
    return _extract_model_and_encoder(load_compatible_joblib(model_path))


def predict_health_risk_ui(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Run health risk prediction and return structured results."""
    model, _ = load_health_risk_pipeline()
    input_df = pd.DataFrame([payload])
    prediction = model.predict(input_df)[0]
    if hasattr(prediction, "item"):
        prediction = prediction.item()

    try:
        proba = model.predict_proba(input_df)[0]
        confidence = float(max(proba) * 100)
        classes = list(getattr(model, "classes_", []))
        probabilities = {str(cls): round(float(p) * 100, 2) for cls, p in zip(classes, proba)}
    except Exception:
        confidence = 85.0
        probabilities = {}

    risk_info = HEALTH_RISK_INFO.get(
        str(prediction),
        {
            "description": "Unknown risk level",
            "recommendations": ["Consult a healthcare provider for proper assessment"],
        },
    )
    return {
        "prediction": str(prediction),
        "confidence": round(confidence, 2),
        "description": risk_info["description"],
        "recommendations": risk_info["recommendations"],
        "vital_signs_analysis": analyze_vital_signs(payload),
        "probabilities": probabilities,
    }


def predict_migraine_ui(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Run migraine classification and return structured results."""
    model, label_encoder = load_migraine_pipeline()
    input_df = pd.DataFrame([payload])
    raw_pred = model.predict(input_df)[0]
    if hasattr(raw_pred, "item"):
        raw_pred = raw_pred.item()

    if label_encoder is not None:
        migraine_name = str(label_encoder.inverse_transform([raw_pred])[0])
    elif isinstance(raw_pred, int):
        migraine_name = MIGRAINE_FALLBACK_MAP.get(raw_pred, "Unknown")
    else:
        migraine_name = str(raw_pred)

    try:
        proba = model.predict_proba(input_df)[0]
        confidence = float(max(proba) * 100)
    except Exception:
        confidence = 85.0

    info = MIGRAINE_TYPES.get(
        migraine_name,
        {
            "description": "Unknown migraine type",
            "risk_level": "Unknown",
            "recommendations": ["Consult a healthcare provider for proper diagnosis"],
        },
    )
    return {
        "prediction": migraine_name,
        "confidence": round(confidence, 2),
        "description": info["description"],
        "risk_level": info["risk_level"],
        "recommendations": info["recommendations"],
    }


def _clean_api_key(raw_key: Any) -> str:
    """Normalize an API key read from UI input or secrets."""
    return str(raw_key).strip().strip('"').strip("'").strip()


def _get_secret_gemini_key() -> str:
    """Read GEMINI_API_KEY from Streamlit secrets if available."""
    try:
        secret_key = st.secrets.get("GEMINI_API_KEY") or st.secrets.get("gemini_api_key")
        if secret_key:
            return _clean_api_key(secret_key)
    except Exception:
        pass
    return ""


def _resolve_gemini_service(manual_api_key: str) -> MedicalAIService:
    """Resolve MedicalAIService from manual override, Streamlit secrets, or backend config."""
    cleaned_manual = _clean_api_key(manual_api_key) if manual_api_key else ""
    if cleaned_manual:
        return MedicalAIService(cleaned_manual)
    secret_key = _get_secret_gemini_key()
    if secret_key:
        return MedicalAIService(secret_key)
    return get_medical_ai_service()


def render_health_risk_tab() -> None:
    st.subheader("Vital Signs Health Risk Assessment")
    st.caption("Predicts overall health risk (Normal, Low, Medium, High) from clinical vital signs.")

    with st.form("health_risk_form"):
        col1, col2, col3 = st.columns(3)
        with col1:
            patient_id = st.text_input("Patient ID", value="PATIENT-001")
            respiratory_rate = st.number_input("Respiratory Rate (breaths/min)", 4.0, 60.0, 16.0, 1.0)
            oxygen_saturation = st.number_input("Oxygen Saturation (%)", 50.0, 100.0, 98.0, 0.5)
        with col2:
            systolic_bp = st.number_input("Systolic Blood Pressure (mmHg)", 50.0, 260.0, 120.0, 1.0)
            heart_rate = st.number_input("Heart Rate (bpm)", 25.0, 220.0, 72.0, 1.0)
            temperature = st.number_input("Body Temperature (°C)", 30.0, 43.0, 37.0, 0.1)
        with col3:
            o2_scale = st.selectbox("O2 Scale", options=[1, 2], index=0)
            consciousness = st.selectbox(
                "Consciousness (AVPU+C)",
                options=list(CONSCIOUSNESS_LABELS.keys()),
                format_func=lambda k: CONSCIOUSNESS_LABELS[k],
            )
            on_oxygen = st.selectbox("Supplemental Oxygen", options=[0, 1], format_func=lambda v: "Yes" if v == 1 else "No")

        submitted = st.form_submit_button("Predict Health Risk", type="primary")

    if submitted:
        payload = {
            "Patient_ID": patient_id or "PATIENT-001",
            "Respiratory_Rate": float(respiratory_rate),
            "Oxygen_Saturation": float(oxygen_saturation),
            "O2_Scale": int(o2_scale),
            "Systolic_BP": float(systolic_bp),
            "Heart_Rate": float(heart_rate),
            "Temperature": float(temperature),
            "Consciousness": consciousness,
            "On_Oxygen": int(on_oxygen),
        }
        with st.spinner("Running health risk model..."):
            result = predict_health_risk_ui(payload)

        m1, m2 = st.columns(2)
        m1.metric("Predicted Risk", result["prediction"])
        m2.metric("Confidence", f"{result['confidence']}%")
        st.info(result["description"])

        if result["probabilities"]:
            st.markdown("**Class Probabilities (%)**")
            st.bar_chart(pd.Series(result["probabilities"]))

        st.markdown("**Vital Signs Analysis**")
        for item in result["vital_signs_analysis"]:
            st.write(f"- {item}")

        st.markdown("**Recommendations**")
        for rec in result["recommendations"]:
            st.write(f"- {rec}")


def render_migraine_tab() -> None:
    st.subheader("Migraine Type Classification")
    st.caption("Classifies migraine type using clinical history and neurological symptoms.")

    with st.form("migraine_form"):
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            age = st.number_input("Age", 5, 100, 30, 1)
            duration = st.number_input("Duration (days)", 1, 14, 1, 1)
            frequency = st.number_input("Frequency (per month)", 0, 31, 5, 1)
            location = st.selectbox("Location (0-2)", [0, 1, 2], index=1)
            character = st.selectbox("Character (0-2)", [0, 1, 2], index=1)
            intensity = st.selectbox("Intensity (0-3)", [0, 1, 2, 3], index=2)
        with c2:
            nausea = st.checkbox("Nausea", value=True)
            vomit = st.checkbox("Vomiting", value=False)
            phonophobia = st.checkbox("Phonophobia (sound sensitivity)", value=True)
            photophobia = st.checkbox("Photophobia (light sensitivity)", value=True)
            visual = st.selectbox("Visual Aura (0-4)", [0, 1, 2, 3, 4], index=1)
            sensory = st.selectbox("Sensory Aura (0-2)", [0, 1, 2], index=2)
        with c3:
            dysphasia = st.checkbox("Dysphasia (speech difficulty)", value=False)
            dysarthria = st.checkbox("Dysarthria (slurred speech)", value=False)
            vertigo = st.checkbox("Vertigo", value=False)
            tinnitus = st.checkbox("Tinnitus", value=False)
            hypoacusis = st.checkbox("Hypoacusis (hearing loss)", value=False)
            diplopia = st.checkbox("Diplopia (double vision)", value=False)
        with c4:
            defect = st.checkbox("Visual Field Defect", value=False)
            ataxia = st.checkbox("Ataxia (loss of coordination)", value=False)
            conscience = st.checkbox("Altered Consciousness", value=False)
            paresthesia = st.checkbox("Paresthesia (tingling)", value=False)
            dpf = st.checkbox("Family History (DPF)", value=False)

        submitted = st.form_submit_button("Predict Migraine Type", type="primary")

    if submitted:
        payload = {
            "Age": int(age),
            "Duration": int(duration),
            "Frequency": int(frequency),
            "Location": int(location),
            "Character": int(character),
            "Intensity": int(intensity),
            "Nausea": int(nausea),
            "Vomit": int(vomit),
            "Phonophobia": int(phonophobia),
            "Photophobia": int(photophobia),
            "Visual": int(visual),
            "Sensory": int(sensory),
            "Dysphasia": int(dysphasia),
            "Dysarthria": int(dysarthria),
            "Vertigo": int(vertigo),
            "Tinnitus": int(tinnitus),
            "Hypoacusis": int(hypoacusis),
            "Diplopia": int(diplopia),
            "Defect": int(defect),
            "Ataxia": int(ataxia),
            "Conscience": int(conscience),
            "Paresthesia": int(paresthesia),
            "DPF": int(dpf),
        }
        with st.spinner("Running migraine classification model..."):
            result = predict_migraine_ui(payload)

        m1, m2, m3 = st.columns(3)
        m1.metric("Predicted Type", result["prediction"])
        m2.metric("Confidence", f"{result['confidence']}%")
        m3.metric("Risk Level", result["risk_level"])
        st.info(result["description"])

        st.markdown("**Recommendations**")
        for rec in result["recommendations"]:
            st.write(f"- {rec}")


def render_symptom_analyzer_tab(manual_api_key: str) -> None:
    st.subheader("AI Symptom Analyzer (Gemini)")
    st.caption("Describe symptoms in plain language for AI-assisted medical insights.")

    symptoms = st.text_area(
        "Describe your symptoms",
        placeholder="Example: Persistent throbbing headache on one side with nausea and sensitivity to light for 6 hours.",
        height=120,
    )
    if st.button("Analyze Symptoms", type="primary"):
        if not symptoms.strip():
            st.warning("Please enter a symptom description first.")
            return
        try:
            service = _resolve_gemini_service(manual_api_key)
        except Exception as exc:
            st.error(
                f"Gemini API key not configured: {exc}. "
                "Add `GEMINI_API_KEY` in Streamlit App Secrets or enter it in the sidebar."
            )
            return

        with st.spinner("Analyzing symptoms with Gemini..."):
            analysis = service.analyze_symptoms(symptoms.strip())

        if analysis.get("error"):
            st.error(analysis["error"])
            return

        if analysis.get("symptom_summary"):
            st.info(analysis["symptom_summary"])

        diagnoses = analysis.get("possible_diagnoses") or analysis.get("diagnoses", [])
        if diagnoses:
            st.markdown("**Possible Conditions**")
            for diag in diagnoses:
                st.write(
                    f"- **{diag.get('condition', 'Unknown')}** "
                    f"({diag.get('probability', 0)}% | Severity: {diag.get('severity', 'Unknown')} | "
                    f"Urgency: {diag.get('urgency', 'Unknown')}): {diag.get('explanation', '')}"
                )

        risk = analysis.get("risk_assessment", {})
        if risk:
            st.markdown(f"**Overall Risk Level:** {risk.get('overall_risk_level', 'Unknown')}")
            if risk.get("prognosis"):
                st.write(risk["prognosis"])

        doctor = analysis.get("doctor_recommendations", {})
        if doctor:
            st.markdown(f"**Recommended Specialist:** {doctor.get('specialist_type', 'General Practitioner')} ({doctor.get('urgency', '')})")

        home_care = analysis.get("home_care", {})
        if home_care.get("when_to_seek_emergency"):
            st.warning("Seek emergency care if you notice: " + ", ".join(home_care["when_to_seek_emergency"]))


def main() -> None:
    st.set_page_config(page_title="UpHealth AI Platform", page_icon="🩺", layout="wide")
    st.title("UpHealth — AI-Powered Healthcare Platform")
    st.caption("Educational decision-support tool. Always consult qualified healthcare professionals for medical advice.")

    with st.sidebar:
        st.header("Configuration")
        secret_key = _get_secret_gemini_key()
        if secret_key:
            st.caption(f"Streamlit Secret active: `{MedicalAIService._mask_api_key(secret_key)}`")
        else:
            st.caption("No `GEMINI_API_KEY` found in Streamlit Secrets.")

        manual_api_key = ""
        if st.checkbox("Use custom Gemini API key", value=False):
            manual_api_key = st.text_input(
                "Gemini API Key",
                type="password",
                help="Overrides Streamlit Secrets for this session.",
            )

    tab1, tab2, tab3 = st.tabs(["Health Risk Assessment", "Migraine Classification", "AI Symptom Analyzer"])
    with tab1:
        render_health_risk_tab()
    with tab2:
        render_migraine_tab()
    with tab3:
        render_symptom_analyzer_tab(manual_api_key)


if __name__ == "__main__":
    main()

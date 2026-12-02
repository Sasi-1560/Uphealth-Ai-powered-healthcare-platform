// API Configuration
const trimTrailingSlash = (url) => url.replace(/\/+$/, '');

const FASTAPI_BASE_URL = trimTrailingSlash(
    process.env.NEXT_PUBLIC_FASTAPI_URL || 'http://localhost:8000'
);

const EXPRESS_BASE_URL = trimTrailingSlash(
    process.env.NEXT_PUBLIC_EXPRESS_URL || 'http://localhost:5000'
);

const API_CONFIG = {
    // FastAPI server (for ML predictions & AI symptom analysis)
    FASTAPI_BASE_URL,

    // Express.js server (for auth & prediction history)
    EXPRESS_BASE_URL,

    // Current active API base URL
    BASE_URL: FASTAPI_BASE_URL,

    AUTH_ENDPOINTS: {
        LOGIN: `${EXPRESS_BASE_URL}/api/auth/login`,
        SIGNUP: `${EXPRESS_BASE_URL}/api/auth/signup`,
        PROFILE: `${EXPRESS_BASE_URL}/api/auth/profile`
    },

    PREDICTION_ENDPOINTS: {
        MIGRAINE: `${FASTAPI_BASE_URL}/api/predictions/migraine`,
        HEALTH_RISK: `${FASTAPI_BASE_URL}/api/predictions/health-risk`
    },

    AI_ENDPOINTS: {
        SYMPTOM_ANALYZER: `${FASTAPI_BASE_URL}/api/symptom-analyzer/analyze`
    }
};

export default API_CONFIG;


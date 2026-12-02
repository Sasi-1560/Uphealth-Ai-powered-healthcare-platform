require('dotenv').config();
const express = require('express');
const cors = require('cors');
const mongoose = require('mongoose');
const connectDB = require('./config/database');
const authRoutes = require('./routes/auth');
const predictionRoutes = require('./routes/predictions_new');
const predictionWithHistoryRoutes = require('./routes/predictions_with_history');

const app = express();
const PORT = process.env.PORT || 5000;

const parseAllowedOrigins = () => {
    const raw = process.env.ALLOWED_ORIGINS || process.env.FRONTEND_URL || '';
    const configured = raw
        .split(',')
        .map((origin) => origin.trim().replace(/\/+$/, ''))
        .filter(Boolean);

    const devOrigins = ['http://localhost:3000', 'http://localhost:3001', 'http://127.0.0.1:3000', 'http://127.0.0.1:3001'];
    return Array.from(new Set([...configured, ...(process.env.NODE_ENV === 'production' ? [] : devOrigins)]));
};

const allowedOrigins = parseAllowedOrigins();
const allowVercelPreviews = process.env.ALLOW_VERCEL_PREVIEWS === 'true';
const allowRenderSubdomains = process.env.ALLOW_RENDER_SUBDOMAINS === 'true';

// Middleware
app.use(cors({
    origin: (origin, callback) => {
        if (!origin) return callback(null, true);
        const normalized = origin.replace(/\/+$/, '');
        if (allowedOrigins.includes(normalized)) {
            return callback(null, true);
        }
        if (allowVercelPreviews && /^https:\/\/[a-z0-9-]+\.vercel\.app$/i.test(normalized)) {
            return callback(null, true);
        }
        if (allowRenderSubdomains && /^https:\/\/[a-z0-9-]+\.onrender\.com$/i.test(normalized)) {
            return callback(null, true);
        }
        return callback(new Error(`CORS policy blocked origin: ${origin}`));
    },
    credentials: true
}));

app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true, limit: '10mb' }));

let lastDbError = null;

// Health check endpoint
app.get('/health', (req, res) => {
    const dbConnected = mongoose.connection.readyState === 1;
    res.status(200).json({
        success: true,
        message: 'UpHealth Backend Server is running',
        database: dbConnected ? 'connected' : 'disconnected',
        ...(dbConnected || !lastDbError ? {} : { dbError: lastDbError }),
        timestamp: new Date().toISOString(),
        environment: process.env.NODE_ENV || 'development'
    });
});

// API Routes
app.use('/api/auth', authRoutes);
app.use('/api/predictions', predictionRoutes);
app.use('/api/predictions-v2', predictionWithHistoryRoutes); // New route with history

// Error handling middleware
app.use((err, req, res, next) => {
    console.error('Error:', err);
    
    if (err.name === 'ValidationError') {
        return res.status(400).json({
            success: false,
            message: 'Validation Error',
            errors: Object.values(err.errors).map(e => e.message)
        });
    }
    
    if (err.name === 'CastError') {
        return res.status(400).json({
            success: false,
            message: 'Invalid ID format'
        });
    }
    
    if (err.code === 11000) {
        return res.status(400).json({
            success: false,
            message: 'Duplicate field value entered'
        });
    }
    
    res.status(500).json({
        success: false,
        message: 'Internal Server Error'
    });
});

// 404 handler
app.use('*', (req, res) => {
    res.status(404).json({
        success: false,
        message: 'Route not found'
    });
});

// Start server
const startServer = () => {
    app.listen(PORT, '0.0.0.0', () => {
        console.log(`🚀 UpHealth Backend Server running on port ${PORT}`);
        console.log(`📊 Health check: http://localhost:${PORT}/health`);
        console.log(`🔐 Auth API: http://localhost:${PORT}/api/auth`);
    });

    connectDB()
        .then(() => {
            lastDbError = null;
        })
        .catch((error) => {
            lastDbError = error.message;
            console.error('⚠️ Initial MongoDB connection failed (will retry on requests):', error.message);
        });
};

startServer();

module.exports = app;

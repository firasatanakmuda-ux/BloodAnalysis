from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import os
from motor.motor_asyncio import AsyncIOMotorClient
import uuid
from datetime import datetime
import cv2
import numpy as np
from io import BytesIO
from PIL import Image
import base64
from typing import Optional, List
import asyncio

# Initialize FastAPI app
app = FastAPI(title="Blood Cell Analysis API")

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database configuration
MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "blood_analysis_db")

# Global database client
db_client: Optional[AsyncIOMotorClient] = None
db = None

@app.on_event("startup")
async def startup_db_client():
    global db_client, db
    db_client = AsyncIOMotorClient(MONGO_URL)
    db = db_client[DB_NAME]
    print(f"Connected to MongoDB at {MONGO_URL}")

@app.on_event("shutdown")
async def shutdown_db_client():
    if db_client:
        db_client.close()

class BloodCellAnalyzer:
    """Blood cell blockage detection analyzer"""
    
    def __init__(self):
        self.blockage_threshold = 0.3  # Threshold for blockage detection
    
    def preprocess_image(self, image_array):
        """Preprocess the image for analysis"""
        # Convert to grayscale
        gray = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
        
        # Apply Gaussian blur to reduce noise
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # Enhance contrast using CLAHE
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(blurred)
        
        return enhanced
    
    def detect_cells(self, processed_image):
        """Detect blood cells using contour detection"""
        # Apply threshold to get binary image
        _, binary = cv2.threshold(processed_image, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Find contours
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Filter contours by area (cell size)
        min_area = 100
        max_area = 5000
        cells = [cnt for cnt in contours if min_area < cv2.contourArea(cnt) < max_area]
        
        return cells, binary
    
    def analyze_blockage(self, image_array, cells):
        """Analyze cells for potential blockages"""
        blockage_indicators = []
        total_cells = len(cells)
        
        if total_cells == 0:
            return {
                "blockage_detected": False,
                "blockage_severity": "None",
                "affected_cells": 0,
                "total_cells": 0,
                "blockage_percentage": 0,
                "indicators": []
            }
        
        gray = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
        
        for i, cell in enumerate(cells):
            # Create mask for the cell
            mask = np.zeros(gray.shape, np.uint8)
            cv2.drawContours(mask, [cell], -1, 255, -1)
            
            # Extract cell region
            cell_region = cv2.bitwise_and(gray, gray, mask=mask)
            
            # Calculate cell properties
            area = cv2.contourArea(cell)
            perimeter = cv2.arcLength(cell, True)
            
            # Circularity (normal cells should be roughly circular)
            if perimeter > 0:
                circularity = 4 * np.pi * area / (perimeter * perimeter)
            else:
                circularity = 0
            
            # Density analysis (blocked cells may have irregular density)
            cell_pixels = cell_region[cell_region > 0]
            if len(cell_pixels) > 0:
                mean_intensity = np.mean(cell_pixels)
                std_intensity = np.std(cell_pixels)
            else:
                mean_intensity = 0
                std_intensity = 0
            
            # Blockage indicators
            is_irregular_shape = circularity < 0.5
            is_high_density_variation = std_intensity > 30
            is_abnormal_size = area > 3000 or area < 200
            
            if is_irregular_shape or is_high_density_variation or is_abnormal_size:
                blockage_indicators.append({
                    "cell_id": i,
                    "circularity": circularity,
                    "area": int(area),
                    "mean_intensity": float(mean_intensity),
                    "std_intensity": float(std_intensity),
                    "irregular_shape": is_irregular_shape,
                    "high_density_variation": is_high_density_variation,
                    "abnormal_size": is_abnormal_size
                })
        
        affected_cells = len(blockage_indicators)
        blockage_percentage = (affected_cells / total_cells) * 100 if total_cells > 0 else 0
        
        # Determine blockage severity
        if blockage_percentage >= 30:
            severity = "Severe"
            blockage_detected = True
        elif blockage_percentage >= 15:
            severity = "Moderate"
            blockage_detected = True
        elif blockage_percentage >= 5:
            severity = "Mild"
            blockage_detected = True
        else:
            severity = "None"
            blockage_detected = False
        
        return {
            "blockage_detected": blockage_detected,
            "blockage_severity": severity,
            "affected_cells": affected_cells,
            "total_cells": total_cells,
            "blockage_percentage": round(blockage_percentage, 2),
            "indicators": blockage_indicators
        }
    
    def analyze_image(self, image_array):
        """Complete analysis pipeline"""
        try:
            # Preprocess image
            processed = self.preprocess_image(image_array)
            
            # Detect cells
            cells, binary_image = self.detect_cells(processed)
            
            # Analyze for blockages
            blockage_analysis = self.analyze_blockage(image_array, cells)
            
            return {
                "success": True,
                "analysis": blockage_analysis,
                "processing_info": {
                    "image_shape": image_array.shape,
                    "cells_detected": len(cells)
                }
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "analysis": None
            }

# Initialize analyzer
analyzer = BloodCellAnalyzer()

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "Blood Cell Analysis API"}

@app.post("/api/analyze-blood-sample")
async def analyze_blood_sample(file: UploadFile = File(...)):
    """Analyze uploaded blood sample image for blockages"""
    try:
        # Validate file type
        if not file.content_type.startswith('image/'):
            raise HTTPException(status_code=400, detail="File must be an image")
        
        # Read image file
        image_data = await file.read()
        
        # Convert to PIL Image
        pil_image = Image.open(BytesIO(image_data))
        
        # Convert to RGB if necessary
        if pil_image.mode != 'RGB':
            pil_image = pil_image.convert('RGB')
        
        # Convert to numpy array
        image_array = np.array(pil_image)
        
        # Perform analysis
        analysis_result = analyzer.analyze_image(image_array)
        
        if not analysis_result["success"]:
            raise HTTPException(status_code=500, detail=f"Analysis failed: {analysis_result['error']}")
        
        # Create analysis record
        analysis_record = {
            "analysis_id": str(uuid.uuid4()),
            "filename": file.filename,
            "file_size": len(image_data),
            "analysis_timestamp": datetime.utcnow(),
            "results": analysis_result["analysis"],
            "processing_info": analysis_result["processing_info"]
        }
        
        # Store in database
        await db.blood_analyses.insert_one(analysis_record)
        
        return {
            "success": True,
            "analysis_id": analysis_record["analysis_id"],
            "results": analysis_result["analysis"],
            "recommendations": get_recommendations(analysis_result["analysis"])
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing image: {str(e)}")

@app.get("/api/analysis-history")
async def get_analysis_history(limit: int = 10):
    """Get recent analysis history"""
    try:
        cursor = db.blood_analyses.find().sort("analysis_timestamp", -1).limit(limit)
        analyses = []
        
        async for analysis in cursor:
            # Convert ObjectId to string for JSON serialization
            analysis["_id"] = str(analysis["_id"])
            analyses.append(analysis)
        
        return {
            "success": True,
            "analyses": analyses
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving history: {str(e)}")

@app.get("/api/analysis/{analysis_id}")
async def get_analysis_details(analysis_id: str):
    """Get detailed analysis results"""
    try:
        analysis = await db.blood_analyses.find_one({"analysis_id": analysis_id})
        
        if not analysis:
            raise HTTPException(status_code=404, detail="Analysis not found")
        
        # Convert ObjectId to string
        analysis["_id"] = str(analysis["_id"])
        
        return {
            "success": True,
            "analysis": analysis,
            "recommendations": get_recommendations(analysis["results"])
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving analysis: {str(e)}")

def get_recommendations(analysis_results):
    """Generate recommendations based on analysis results"""
    recommendations = []
    
    if not analysis_results["blockage_detected"]:
        recommendations.append({
            "type": "normal",
            "message": "No significant blockages detected. Blood flow appears normal.",
            "action": "Continue regular monitoring."
        })
    else:
        severity = analysis_results["blockage_severity"]
        percentage = analysis_results["blockage_percentage"]
        
        if severity == "Severe":
            recommendations.extend([
                {
                    "type": "urgent",
                    "message": f"Severe blockage detected ({percentage}% of cells affected).",
                    "action": "Immediate medical consultation recommended."
                },
                {
                    "type": "treatment",
                    "message": "Consider anticoagulant therapy under medical supervision.",
                    "action": "Consult hematologist for comprehensive evaluation."
                }
            ])
        elif severity == "Moderate":
            recommendations.extend([
                {
                    "type": "warning",
                    "message": f"Moderate blockage detected ({percentage}% of cells affected).",
                    "action": "Schedule medical consultation within 48 hours."
                },
                {
                    "type": "monitoring",
                    "message": "Monitor symptoms and blood flow regularly.",
                    "action": "Repeat analysis in 24 hours if symptoms persist."
                }
            ])
        elif severity == "Mild":
            recommendations.extend([
                {
                    "type": "caution",
                    "message": f"Mild blockage indicators detected ({percentage}% of cells affected).",
                    "action": "Monitor condition and consider lifestyle modifications."
                },
                {
                    "type": "lifestyle",
                    "message": "Maintain proper hydration and avoid prolonged immobility.",
                    "action": "Repeat analysis in 72 hours if concerned."
                }
            ])
    
    return recommendations

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
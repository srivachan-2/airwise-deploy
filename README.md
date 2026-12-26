# 🌿 AirWise — Air Quality Prediction System

AirWise is a lightweight machine learning web application that estimates the Air Quality Index (AQI) from pollutant concentrations and visualizes historical air quality trends across Indian cities.

## 🌐 Live Demo

**[Launch AirWise](https://airwise-deploy-production.up.railway.app/)**

[![Deployment](https://img.shields.io/badge/Deployment-Railway-7B3FE4?logo=railway)](https://airwise-deploy-production.up.railway.app/)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![PHP](https://img.shields.io/badge/PHP-777BB4?logo=php&logoColor=white)
![Machine Learning](https://img.shields.io/badge/Machine%20Learning-Scikit--learn-F7931E?logo=scikitlearn&logoColor=white)

## 📖 About the Project

AirWise uses Decision Tree Regression to estimate AQI based on historical air pollution data from India.

The application provides a simple interface for entering pollutant measurements, estimating AQI, exploring historical trends, and understanding model performance.

It uses conventional machine learning rather than computationally expensive AI models.

## ✨ Features

- AQI estimation using seven pollutant measurements.
- Automatic air quality categorization.
- Built-in example readings.
- Input validation and reset functionality.
- Interactive city-wise historical AQI visualization.
- Model performance evaluation.
- Clean and minimal user interface.
- Lightweight machine learning backend.
- Public deployment on Railway.

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Web Interface | PHP |
| Backend | Python |
| Machine Learning | Scikit-learn |
| Numerical Processing | NumPy |
| Algorithm | Decision Tree Regression |
| Local Development | XAMPP, Apache |
| Deployment | Railway |
| Version Control | Git, GitHub |

## 📊 Dataset

The project uses the **Air Quality Data in India** dataset published by Rohan Rao on Kaggle.

- **Dataset:** [Air Quality Data in India](https://www.kaggle.com/datasets/rohanrao/air-quality-data-in-india)
- **Source file:** `city_day.csv`
- **Observation period:** January 2015 – July 2020
- **Target variable:** Air Quality Index (AQI)

## 🧪 Input Parameters

| Pollutant | Description | Unit |
|---|---|---|
| PM2.5 | Fine particulate matter | µg/m³ |
| PM10 | Particulate matter | µg/m³ |
| NO | Nitric oxide | µg/m³ |
| NO₂ | Nitrogen dioxide | µg/m³ |
| CO | Carbon monoxide | mg/m³ |
| SO₂ | Sulphur dioxide | µg/m³ |
| O₃ | Ozone | µg/m³ |

All seven input values must be nonnegative.

## 🧠 Machine Learning Methodology

1. Load the historical air quality dataset.
2. Select relevant pollutant features.
3. Split observations chronologically into training and testing data.
4. Handle missing pollutant measurements using median imputation.
5. Train a Decision Tree Regression model.
6. Evaluate the model using later-date observations.
7. Integrate the model with the web application.
8. Display the estimated AQI and its category.

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[User] --> B[Web Interface]
    B --> C[Input Validation]
    C --> D[Python Backend]
    D --> E[Decision Tree Model]
    E --> F[Estimated AQI]
    F --> G[AQI Category and Results]

    H[Historical Dataset] --> I[Monthly AQI Aggregation]
    I --> J[City-wise Historical Chart]
    J --> B
```

## 📈 Model Performance

The deployed application reports the following results on a chronological holdout:

| Evaluation Metric | Result |
|---|---:|
| Mean Absolute Error (MAE) | 19.34 |
| Root Mean Squared Error (RMSE) | 33.66 |
| R² Score | 0.8951 |
| Testing Records | 8,832 |
| Testing Period | May 2019 – July 2020 |

MAE and RMSE are measured in AQI points. R² represents model fit and should not be interpreted as an accuracy percentage.

## 🚦 AQI Classification

| AQI Range | Air Quality Category |
|---|---|
| 0–50 | 🟢 Good |
| 51–100 | 🟡 Satisfactory |
| 101–200 | 🟠 Moderate |
| 201–300 | 🔴 Poor |
| 301–400 | 🟣 Very Poor |
| 401–500 | 🟤 Severe |

## 💻 Example Prediction

| Pollutant | Reading |
|---|---:|
| PM2.5 | 73.24 |
| PM10 | 141.54 |
| NO | 0.92 |
| NO₂ | 18.22 |
| CO | 0.92 |
| SO₂ | 27.64 |
| O₃ | 133.36 |

**Estimated AQI:** `162.3`

**Category:** Moderate

## 🚀 Deployment

AirWise is publicly deployed on Railway.

Visit the application at:

https://airwise-deploy-production.up.railway.app/

## 🔮 Future Enhancements

- Improved model evaluation and validation.
- Additional historical data visualizations.
- Comparison with lightweight regression algorithms.
- Downloadable AQI estimation reports.
- Improved accessibility and mobile responsiveness.

## ⚠️ Disclaimer

AirWise estimates AQI using historical observations.

It does not provide real-time air quality monitoring or future AQI forecasting. Its results should not be considered a substitute for official air quality measurements.

## 🙏 Acknowledgments

- Rohan Rao — Air Quality Data in India dataset.
- Scikit-learn — Machine learning framework.
- Railway — Application hosting.
- Apache Friends — XAMPP development environment.

---

<p align="center">
  <b>🌿 AirWise — A clearer view of the air around you.</b>
</p>

<p align="center">
  If you find this project useful, consider giving the repository a ⭐.
</p>
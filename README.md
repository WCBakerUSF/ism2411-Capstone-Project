# ism2411-Capstone-Project-Shipping-Analysis
# William Baker

# Video Overview: 


# Repo Map
.
├── README.md
├── requirements.txt
├── capstone_williambaker.py
├── data/
│   ├── capstone_shipments.csv   # Raw data
│   └── clean_data.csv           # Generated after analysis
├── charts/                      # Generated charts for questions
└── output/
    └── pdf/
        └── capstone_analysis_report.pdf


## Business questions

1. Which carriers have the highest on-time delivery rate?
2. Which warehouses have the longest average delivery delay?
3. Which product categories have the highest freight cost as a share of order value?

# Run the code

1. From the repository root, use a Python3 environment.
2. Install the dependencies from requirements.txt with `python -m pip install -r requirements.txt` (pandas, matplotlib, and seaborn).
3. Run `python3 capstone_williambaker.py` to analyze the bundled `data/capstone_shipments.csv`.
4. If you want to use another CSV, run `python3 capstone_williambaker.py "path/to/file.csv"`; cleaned data and charts are saved under the repository.

# AI Disclosure
# AI tools such as ChatGPT and Claude AI were utilized in the making of this project to help structure the script and debug, while also explaining some Python functions

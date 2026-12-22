# Deploy Calculated THA dashboard
1. Create a separate GitHub repository, e.g. `Calculated-THA-Dashboard` (do not overwrite the THA Prediction Model).
2. Upload `tha_calculated_dashboard.py` and rename `tha_calculated_requirements.txt` to `requirements.txt` in that repository.
3. At https://share.streamlit.io select Create app > existing repository, main branch, main file `tha_calculated_dashboard.py`.
4. Deploy, then test manual calculation and bulk Excel upload.
5. If using a private repo, check Streamlit Community Cloud private-app limits. Keep confidential operational data out of public repositories.

"""
setup.py — One-time setup: copies raw CSV into the project dataset/ folder
Run once before starting app.py
"""
import shutil, os

src = r"C:\Users\ADMIN\Downloads\netflix_titles.csv"
dst = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dataset", "netflix_titles.csv")
os.makedirs(os.path.dirname(dst), exist_ok=True)
shutil.copy2(src, dst)
print(f"Copied: {src}")
print(f"    to: {dst}")
print("Dataset ready. Run:  python app.py")

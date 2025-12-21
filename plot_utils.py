import matplotlib.pyplot as plt
import pandas as pd
import os

def generate_plot_from_csv(csv_file, testname, x_col="Time", y_cols=None):
    """
    Generate a plot from CSV log file with given x and y columns.
    Saves PNG with same timestamp as CSV.
    """
    try:
        df = pd.read_csv(csv_file)

        if y_cols is None:
            # By default, plot all numeric columns except time
            y_cols = [col for col in df.columns if col != x_col]

        plt.figure(figsize=(12, 6))
        for col in y_cols:
            if col in df.columns:
                plt.plot(df[x_col], df[col], label=col)

        plt.xlabel(x_col)
        plt.ylabel("Values")
        plt.title(f"Test Results - {testname}")
        plt.xticks(rotation=45)
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.tight_layout()

        # Save with same timestamp as CSV
        png_file = os.path.splitext(csv_file)[0] + ".png"
        plt.savefig(png_file, dpi=300, bbox_inches="tight")
        plt.close()

        print(f"Graph saved: {png_file}")
        return png_file

    except Exception as e:
        print(f"Error generating plot: {e}")
        return None
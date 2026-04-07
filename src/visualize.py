# src/visualize.py

import os
import matplotlib.pyplot as plt


def plot_voltage_vs_time(df, save_path=None):
    plt.figure(figsize=(8, 4))
    plt.plot(df["time_s"], df["voltage_v"])
    plt.xlabel("Time (s)")
    plt.ylabel("Voltage (V)")
    plt.title("Voltage vs Time")
    plt.grid(True)
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=200)
    plt.close()


def plot_current_vs_time(df, save_path=None):
    plt.figure(figsize=(8, 4))
    plt.plot(df["time_s"], df["current_a"])
    plt.xlabel("Time (s)")
    plt.ylabel("Current (A)")
    plt.title("Current vs Time")
    plt.grid(True)
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=200)
    plt.close()


def plot_capacity_vs_time(df, save_path=None):
    plt.figure(figsize=(8, 4))
    plt.plot(df["time_s"], df["cumulative_capacity_ah"])
    plt.xlabel("Time (s)")
    plt.ylabel("Cumulative Discharged Capacity (Ah)")
    plt.title("Cumulative Capacity vs Time")
    plt.grid(True)
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=200)
    plt.close()


def plot_temperature_vs_time(df, save_path=None):
    if "temperature_c" not in df.columns:
        return

    plt.figure(figsize=(8, 4))
    plt.plot(df["time_s"], df["temperature_c"])
    plt.xlabel("Time (s)")
    plt.ylabel("Temperature (°C)")
    plt.title("Temperature vs Time")
    plt.grid(True)
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=200)
    plt.close()

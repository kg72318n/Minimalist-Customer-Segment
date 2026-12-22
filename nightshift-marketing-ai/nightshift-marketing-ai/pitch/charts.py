"""Shared chart style for the pitch app."""
import altair as alt
import pandas as pd
import streamlit as st

BLUE, GRAY, RED = "#2a78d6", "#8a8a85", "#e34948"


def bars(rows, label, value, title, alt_text, colors=None, axis=None, height=None, text=None):
    """Horizontal bars, labelled directly, in the order given."""
    df = pd.DataFrame(rows, columns=[label, value])
    df["Label"] = [text(v) if text else f"{v:,}" for v in df[value]]
    color = alt.Color(f"{label}:N", scale=alt.Scale(domain=list(colors), range=list(colors.values())), legend=None) \
        if colors else alt.value(BLUE)
    base = alt.Chart(df).encode(
        x=alt.X(f"{value}:Q", title=None, axis=axis, scale=alt.Scale(domainMin=0, padding=30)),
        y=alt.Y(f"{label}:N", sort=None, title=None, axis=alt.Axis(labelLimit=260, ticks=False, domain=False)),
        tooltip=[f"{label}:N", alt.Tooltip("Label:N", title=value)],
    )
    marks = base.mark_bar(size=20, cornerRadiusEnd=4).encode(color=color)
    labels = base.mark_text(align="left", dx=6, color=GRAY, fontSize=13).encode(text="Label:N")
    st.markdown(f"**{title}**")
    st.altair_chart((marks + labels).properties(height=height or 44 * len(df)), alt=alt_text)


def donut(rows, title, center, alt_text, slices=None):
    """Circle chart. rows: (name, value, label, colour); the legend carries each label, so colour is never alone.
    slices: optional text to print beside each slice. Rows may share a name, label and colour."""
    df = pd.DataFrame(rows, columns=["Name", "Value", "Label", "Colour"])
    df["Slice"] = slices or ""
    df["Legend"] = df["Name"] + ": " + df["Label"]
    base = alt.Chart(df).encode(
        theta=alt.Theta("Value:Q", stack=True),
        order=alt.Order("Position:Q"),
        color=alt.Color("Legend:N", scale=alt.Scale(domain=list(dict.fromkeys(df["Legend"])), range=list(dict.fromkeys(df["Colour"]))),
                        legend=alt.Legend(title=None, orient="bottom", direction="vertical", labelFontSize=14, labelLimit=320)),
        tooltip=["Name:N", alt.Tooltip("Label:N", title="Share")],
    ).transform_window(Position="row_number()")
    ring = base.mark_arc(innerRadius=62, outerRadius=100, padAngle=0.02, cornerRadius=3)
    middle = alt.Chart(pd.DataFrame({"t": [center]})).mark_text(fontSize=26, fontWeight="bold", color=GRAY).encode(text="t:N")
    layers = ring + middle
    if slices:
        layers += base.mark_text(radius=132, fontSize=13, fontWeight="bold").encode(text="Slice:N", color=alt.value(GRAY))
    st.markdown(f"**{title}**")
    st.altair_chart(layers.properties(height=360 if slices else 320), alt=alt_text)

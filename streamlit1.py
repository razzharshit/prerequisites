import streamlit as st
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt

st.title("📚 Course Prerequisite Visualizer")

# -----------------------------
# Load original dataset (for cycles)
# -----------------------------
df_original = pd.read_csv("uiuc-prerequisites.csv")

# Reshape wide → long
edge_list_original = df_original.melt(
    id_vars=["Course"],
    value_vars=[str(i) for i in range(10)],
    var_name="PrereqIndex",
    value_name="Prerequisite"
).dropna(subset=["Prerequisite"])
edge_list_original = edge_list_original[["Course", "Prerequisite"]]

# Build graph for cycle detection
G_original = nx.DiGraph()
G_original.add_edges_from(edge_list_original.itertuples(index=False, name=None))
G_original.remove_edges_from(nx.selfloop_edges(G_original))

# Detect cycles
cycles = list(nx.simple_cycles(G_original))
cycle_courses = set()
for cyc in cycles:
    cycle_courses.update(cyc)

# -----------------------------
# Load cleaned graph
# -----------------------------
df_cleaned = pd.read_csv("cleaned_prerequisites.csv")
G_cleaned = nx.DiGraph()
for _, row in df_cleaned.iterrows():
    if row["Course"] != row["Prerequisite"]:
        G_cleaned.add_edge(row["Prerequisite"], row["Course"])
G_cleaned.remove_edges_from(nx.selfloop_edges(G_cleaned))

# -----------------------------
# Function to get subgraph
# -----------------------------
def get_subgraph(start_courses, max_depth=3):
    if isinstance(start_courses, str):
        start_courses = [start_courses]
    
    edges = []
    queue = [(course, 0) for course in start_courses]
    node_depths = {course: 0 for course in start_courses}
    
    while queue:
        current, depth = queue.pop(0)
        if depth < max_depth:
            for neighbor in G_cleaned.successors(current):
                edges.append((current, neighbor))
                if neighbor not in node_depths or depth+1 < node_depths[neighbor]:
                    node_depths[neighbor] = depth+1
                    queue.append((neighbor, depth+1))
    
    subG = nx.DiGraph()
    subG.add_edges_from(edges)
    return subG, node_depths

# -----------------------------
# Streamlit UI
# -----------------------------
all_courses = sorted(list(set(df_cleaned["Course"]).union(set(df_cleaned["Prerequisite"]))))
selected_courses = st.multiselect("Select starting course(s):", all_courses, default=all_courses[:1])
max_depth = st.slider("Select maximum depth:", 1, 10, 3)

if st.button("Show Graph"):
    if not selected_courses:
        st.warning("Please select at least one course.")
    else:
        subG, node_depths = get_subgraph(selected_courses, max_depth)
        
        # -----------------------------
        # Show cycle warnings
        # -----------------------------
        warning_courses = [c for c in selected_courses if c in cycle_courses]
        if warning_courses:
            st.warning(f"⚠️ The following selected course(s) were part of a cycle in the original CSV: {', '.join(warning_courses)}")
        
        # -----------------------------
        # Draw graph
        # -----------------------------
        node_colors = []
        for node in subG.nodes():
            d = node_depths.get(node, max_depth+1)
            if node in selected_courses:
                node_colors.append("red")
            elif d == 1:
                node_colors.append("green")
            elif d == 2:
                node_colors.append("yellow")
            elif d == 3:
                node_colors.append("blue")
            else:
                node_colors.append("brown")
        
        plt.figure(figsize=(12,10))
        pos = nx.spring_layout(subG, seed=42)
        nx.draw(subG, pos, with_labels=True, node_color=node_colors, node_size=1000, arrows=True)
        st.pyplot(plt)

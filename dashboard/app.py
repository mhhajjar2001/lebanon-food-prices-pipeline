"""Dash views backed by the SQLite warehouse."""
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, Input, Output, dcc, html
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parents[1]


def create_app(database=ROOT / "data" / "warehouse.sqlite"):
    uri = database.resolve().as_uri() + "?mode=ro"
    # The fixed-cohort checks guarantee that every published revision has these governorates.
    with closing(sqlite3.connect(uri, uri=True)) as db:
        governorates = [row[0] for row in db.execute("""
            SELECT governorate FROM annual_governorate
            WHERE year = 2022 ORDER BY since_2019_pct DESC, governorate
        """)]
    ranking_sql = """
        SELECT g.governorate, g.since_2019_pct, SUM(s.markets) AS market_series
        FROM annual_governorate g
        JOIN annual_staple s USING (governorate, year)
        WHERE g.year = 2022
        GROUP BY g.governorate, g.since_2019_pct
        ORDER BY g.since_2019_pct, g.governorate
    """

    app = Dash(__name__, title="Regional Food Price Dynamics in Lebanon")
    app.layout = html.Main([
        html.Header([
            html.H1("Regional Food Price Dynamics in Lebanon"),
            html.P("Retail prices for a fixed basket of red lentils and eggs across eight governorates."),
        ]),
        dcc.Graph(id="ranking", config={"displayModeBar": False}, responsive=True,
                  style={"height": "420px"}),
        html.P("The basket gives each staple equal weight. Each series uses the same market "
               "and package size throughout 2019–2022. Hover over the ranking for coverage."),
        html.Label("Governorate", htmlFor="governorate"),
        dcc.Dropdown(sorted(governorates), governorates[0],
                     id="governorate", clearable=False),
        dcc.Graph(id="trend", config={"displayModeBar": False}, responsive=True,
                  style={"height": "330px"}),
        dcc.Graph(id="context", config={"displayModeBar": False}, responsive=True,
                  style={"height": "500px"}),
        html.P("2022 is the last year with complete, comparable observations for both staples "
               "in all eight governorates. World Bank series describe Lebanon nationally. "
               "The exchange rate is the official annual average. Gaps indicate unavailable values."),
        html.Footer([
            html.A("WFP / HDX food prices (CC BY-IGO)",
                   href="https://data.humdata.org/dataset/wfp-food-prices-for-lebanon"),
            " · ",
            html.A("World Bank Indicators", href="https://data.worldbank.org/country/lebanon"),
        ]),
    ], style={"maxWidth": "1080px", "margin": "auto", "padding": "24px",
              "fontFamily": "Segoe UI, sans-serif", "color": "#172f2c"})

    @app.callback(Output("ranking", "figure"), Output("trend", "figure"), Output("context", "figure"),
                  Input("governorate", "value"))
    def charts(governorate):
        # A live refresh can replace the warehouse. All three charts must read one revision.
        with closing(sqlite3.connect(uri, uri=True)) as db:
            db.execute("BEGIN")
            ranking = pd.read_sql_query(ranking_sql, db)
            regional = pd.read_sql_query("""SELECT * FROM annual_comparison
                                            WHERE governorate = ? ORDER BY year""",
                                         db, params=(governorate,))
            national = pd.read_sql_query(
                "SELECT * FROM national_annual WHERE year BETWEEN 2019 AND 2025 ORDER BY year", db)
        ranking_chart = px.bar(ranking, x="since_2019_pct", y="governorate", orientation="h",
                               color_discrete_sequence=["#145c59"], hover_data=["market_series"],
                               title="Which governorates saw the largest increase?",
                               labels={"since_2019_pct": "Nominal change, 2019–2022 (%)",
                                       "governorate": "Governorate",
                                       "market_series": "Market–staple series"})
        ranking_chart.update_layout(margin=dict(l=24, r=28, t=54, b=50),
                                    paper_bgcolor="white", plot_bgcolor="#f6f7f4")
        trend = px.line(regional, x="year", y="price_index", markers=True,
                        title=f"Fixed-basket price index in {governorate}",
                        color_discrete_sequence=["#145c59"],
                        labels={"year": "Year", "price_index": "Index (2019 = 100)"})
        trend.update_xaxes(dtick=1)
        trend.update_layout(plot_bgcolor="#f6f7f4")
        context = make_subplots(rows=2, cols=1, shared_xaxes=True,
                                subplot_titles=("Annual price change and CPI inflation",
                                                "Official exchange rate"), vertical_spacing=.2)
        for frame, column, label, color, row in [
            (regional, "annual_change_pct", f"{governorate} staple basket", "#145c59", 1),
            (national, "inflation_pct", "Lebanon CPI inflation", "#a35230", 1),
            (national, "official_lbp_per_usd", "Lebanon official exchange rate", "#3f5f8a", 2),
        ]:
            context.add_trace(go.Scatter(x=frame["year"], y=frame[column], name=label,
                                         mode="lines+markers", line={"color": color},
                                         connectgaps=False), row=row, col=1)
        context.update_yaxes(title_text="Annual change (%)", row=1, col=1)
        context.update_yaxes(title_text="LBP per US dollar", row=2, col=1)
        context.update_xaxes(dtick=1, range=[2018.8, 2025.2])
        context.update_layout(plot_bgcolor="#f6f7f4",
                              legend={"orientation": "h", "y": -0.14})
        return ranking_chart, trend, context

    return app


if __name__ == "__main__":
    create_app().run(debug=False)

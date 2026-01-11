"""
Energy Transition Dashboard
Interactive dashboard for analyzing energy transition progress
Built with Plotly for interactive visualizations
"""

import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import Optional, Tuple


class EnergyTransitionDashboard:
    """Creates interactive energy transition dashboard"""
    
    def __init__(self, 
                 production_df: pd.DataFrame,
                 consumption_df: pd.DataFrame,
                 emissions_df: pd.DataFrame):
        """
        Initialize dashboard with data products
        
        Args:
            production_df: Electricity production data
            consumption_df: Energy consumption data
            emissions_df: Gas emissions data
        """
        self.df_prod = production_df
        self.df_cons = consumption_df
        self.df_emis = emissions_df
        self.fig = None
    
    def create_main_dashboard(self, start_year: int = 1990, end_year: int = 2024) -> go.Figure:
        """Create main 4-panel dashboard with optional year filtering"""
        
        # Filter data by year range
        df_prod_filtered = self.df_prod[(self.df_prod['year'] >= start_year) & (self.df_prod['year'] <= end_year)]
        df_cons_filtered = self.df_cons[(self.df_cons['year'] >= start_year) & (self.df_cons['year'] <= end_year)]
        df_emis_filtered = self.df_emis[(self.df_emis['year'] >= start_year) & (self.df_emis['year'] <= end_year)]
        
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                "📊 Renewable Production Trend",
                "⚡ Consumption by Sector",
                "💨 CO₂ Emissions Trajectory",
                "🔄 Renewable vs CO₂ Correlation"
            ),
            specs=[
                [{"secondary_y": False}, {"secondary_y": False}],
                [{"secondary_y": False}, {"secondary_y": True}]
            ],
            vertical_spacing=0.12,
            horizontal_spacing=0.10
        )
        
        # ===== Panel 1: Renewable Production Over Time =====
        try:
            # Afficher la production totale par année (toutes sources)
            total_prod = df_prod_filtered.groupby('year')['value'].sum()
            years = [int(y) for y in total_prod.index]
            values = total_prod.values.tolist()
            
            fig.add_trace(
                go.Scatter(
                    x=years,
                    y=values,
                    name="Total Production",
                    mode='lines+markers',
                    line=dict(color='green', width=3),
                    marker=dict(size=6),
                    fill='tozeroy',
                    fillcolor='rgba(0,255,0,0.2)',
                    hovertemplate='<b>Year: %{x}</b><br>GWH: %{y:,.0f}<extra></extra>'
                ),
                row=1, col=1
            )
            
            fig.update_xaxes(title_text="Year", row=1, col=1)
            fig.update_yaxes(title_text="GWH", row=1, col=1)
        except Exception as e:
            print(f"Warning: Could not create renewable panel: {e}")
        
        # ===== Panel 2: Consumption by Sector =====
        try:
            if 'sector' in df_cons_filtered.columns:
                sector_by_year = df_cons_filtered.groupby(['year', 'sector'])['value'].sum().unstack(fill_value=0)
                
                for sector in sector_by_year.columns:
                    years = [int(y) for y in sector_by_year.index]
                    values = sector_by_year[sector].values.tolist()
                    
                    color_map = {'Industry': '#1f77b4', 'Services': '#ff7f0e', 'Transport': '#d62728'}
                    fig.add_trace(
                        go.Scatter(
                            x=years,
                            y=values,
                            name=sector,
                            mode='lines',
                            line=dict(width=2),
                            stackgroup='consumption',
                            hovertemplate='<b>%{fullData.name}</b><br>Year: %{x}<br>GWH: %{y:,.0f}<extra></extra>'
                        ),
                        row=1, col=2
                    )
                
                fig.update_xaxes(title_text="Year", row=1, col=2)
                fig.update_yaxes(title_text="GWH", row=1, col=2)
        except Exception as e:
            print(f"Warning: Could not create consumption panel: {e}")
        
        # ===== Panel 3: CO₂ Emissions Trend =====
        try:
            # Afficher les émissions totales par année (tous polluants)
            emis_by_year = df_emis_filtered.groupby('year')['value'].sum()
            years = [int(y) for y in emis_by_year.index]
            values = emis_by_year.values.tolist()
            
            fig.add_trace(
                go.Scatter(
                    x=years,
                    y=values,
                    name="Total Emissions",
                    mode='lines+markers',
                    line=dict(color='red', width=3),
                    marker=dict(size=6),
                    fill='tozeroy',
                    fillcolor='rgba(255,0,0,0.1)',
                    hovertemplate='<b>Year: %{x}</b><br>MIO_T: %{y:,.1f}<extra></extra>'
                ),
                row=2, col=1
            )
            
            fig.update_xaxes(title_text="Year", row=2, col=1)
            fig.update_yaxes(title_text="MIO_T", row=2, col=1)
        except Exception as e:
            print(f"Warning: Could not create emissions panel: {e}")
        
        # ===== Panel 4: Total Production vs Total Emissions =====
        try:
            # Total production by year
            prod_total = df_prod_filtered.groupby('year')['value'].sum()
            
            # Total emissions by year
            emis_total = df_emis_filtered.groupby('year')['value'].sum()
            
            # Find common years
            common_years = prod_total.index.intersection(emis_total.index)
            
            if len(common_years) > 0:
                years_list = [int(y) for y in common_years]
                prod_values = prod_total.loc[common_years].values.tolist()
                emis_values = emis_total.loc[common_years].values.tolist()
                
                # Production on primary y-axis
                fig.add_trace(
                    go.Scatter(
                        x=years_list,
                        y=prod_values,
                        name="Total Production (GWH)",
                        mode='lines+markers',
                        line=dict(color='green', width=2),
                        marker=dict(size=8),
                        hovertemplate='<b>Production</b><br>Year: %{x}<br>GWH: %{y:,.0f}<extra></extra>'
                    ),
                    row=2, col=2,
                    secondary_y=False
                )
                
                # Emissions on secondary y-axis
                fig.add_trace(
                    go.Scatter(
                        x=years_list,
                        y=emis_values,
                        name="Total Emissions (MIO_T)",
                        mode='lines+markers',
                        line=dict(color='red', width=2),
                        marker=dict(size=8),
                        hovertemplate='<b>Emissions</b><br>Year: %{x}<br>MIO_T: %{y:,.1f}<extra></extra>'
                    ),
                    row=2, col=2,
                    secondary_y=True
                )
                
                fig.update_xaxes(title_text="Year", row=2, col=2)
                fig.update_yaxes(title_text="GWH", row=2, col=2, secondary_y=False)
                fig.update_yaxes(title_text="MIO_T", row=2, col=2, secondary_y=True)
        except Exception as e:
            print(f"Warning: Could not create correlation panel: {e}")
        
        # Update layout
        fig.update_layout(
            title={
                'text': "<b>🌍 CEEDS Energy Transition Dashboard</b><br>" +
                        f"<sub>Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</sub>",
                'x': 0.5,
                'xanchor': 'center'
            },
            height=900,
            showlegend=True,
            hovermode='x unified',
            template='plotly_white',
            font=dict(size=11)
        )
        
        self.fig = fig
        return fig
    
    def save_dashboard(self, output_path: Path = Path("energy_transition_dashboard.html")) -> None:
        """Save dashboard to HTML file"""
        if self.fig is None:
            raise ValueError("Dashboard not created. Call create_main_dashboard() first.")
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        self.fig.write_html(str(output_path))
        print(f"✅ Dashboard saved to: {output_path}")
    
    def create_renewable_penetration_chart(self, start_year: int = 1990, end_year: int = 2024) -> go.Figure:
        """Create energy production by source analysis"""
        try:
            # Filter data by year range
            df_prod_filtered = self.df_prod[(self.df_prod['year'] >= start_year) & (self.df_prod['year'] <= end_year)]
            
            # Get all sources and their production by year
            source_by_year = df_prod_filtered.groupby(['year', 'siec'])['value'].sum().unstack(fill_value=0)
            
            total_prod = df_prod_filtered.groupby('year')['value'].sum()
            
            fig = go.Figure()
            
            # Get top 8 sources by total production
            top_sources = df_prod_filtered.groupby('siec')['value'].sum().nlargest(8).index
            
            # Stacked bar for top sources
            for source in top_sources:
                if source in source_by_year.columns:
                    years = [int(y) for y in source_by_year.index]
                    pct_values = (source_by_year[source] / total_prod * 100).values.tolist()
                    
                    fig.add_trace(go.Bar(
                        x=years,
                        y=pct_values,
                        name=source,
                        hovertemplate='<b>%{fullData.name}</b><br>Year: %{x}<br>%{y:.1f}%<extra></extra>'
                    ))
            
            fig.update_layout(
                title="<b>Energy Production Share by Source (%)</b>",
                barmode='stack',
                xaxis_title="Year",
                yaxis_title="Percentage of Total Production",
                height=500,
                template='plotly_white'
            )
            
            return fig
        except Exception as e:
            print(f"Could not create renewable penetration chart: {e}")
            return go.Figure()
    
    def create_country_ranking(self) -> go.Figure:
        """Create top countries by production"""
        try:
            # Top 10 countries by total production
            top_countries = self.df_prod.groupby('country')['value'].sum().nlargest(10)
            
            fig = go.Figure(data=[
                go.Bar(
                    x=top_countries.values,
                    y=top_countries.index,
                    orientation='h',
                    marker=dict(
                        color=top_countries.values,
                        colorscale='Viridis',
                        showscale=True
                    ),
                    hovertemplate='<b>%{y}</b><br>Total Production: %{x:,.0f} GWH<extra></extra>'
                )
            ])
            
            fig.update_layout(
                title="<b>Top 10 Countries by Total Electricity Production</b>",
                xaxis_title="GWH",
                yaxis_title="Country",
                height=500,
                template='plotly_white',
                margin=dict(l=100)
            )
            
            return fig
        except Exception as e:
            print(f"Could not create country ranking: {e}")
            return go.Figure()
    
    def create_yoy_growth_analysis(self) -> go.Figure:
        """Create year-over-year growth analysis"""
        try:
            # Production growth
            prod_by_year = self.df_prod.groupby('year')['value'].sum()
            prod_growth = prod_by_year.pct_change() * 100
            
            # Consumption growth
            cons_by_year = self.df_cons.groupby('year')['value'].sum()
            cons_growth = cons_by_year.pct_change() * 100
            
            # Emissions growth
            emis_by_year = self.df_emis.groupby('year')['value'].sum()
            emis_growth = emis_by_year.pct_change() * 100
            
            fig = go.Figure()
            
            # Convert to lists with proper year values
            prod_years = [int(y) for y in prod_growth.index]
            prod_values = prod_growth.values.tolist()
            
            cons_years = [int(y) for y in cons_growth.index]
            cons_values = cons_growth.values.tolist()
            
            emis_years = [int(y) for y in emis_growth.index]
            emis_values = emis_growth.values.tolist()
            
            fig.add_trace(go.Scatter(
                x=prod_years,
                y=prod_values,
                name='Production Growth',
                mode='lines+markers',
                line=dict(color='green', width=2),
                marker=dict(size=6),
                hovertemplate='<b>Production YoY</b><br>Year: %{x}<br>%{y:.2f}%<extra></extra>'
            ))
            
            fig.add_trace(go.Scatter(
                x=cons_years,
                y=cons_values,
                name='Consumption Growth',
                mode='lines+markers',
                line=dict(color='orange', width=2),
                marker=dict(size=6),
                hovertemplate='<b>Consumption YoY</b><br>Year: %{x}<br>%{y:.2f}%<extra></extra>'
            ))
            
            fig.add_trace(go.Scatter(
                x=emis_years,
                y=emis_values,
                name='Emissions Growth',
                mode='lines+markers',
                line=dict(color='red', width=2),
                marker=dict(size=6),
                hovertemplate='<b>Emissions YoY</b><br>Year: %{x}<br>%{y:.2f}%<extra></extra>'
            ))
            
            fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
            
            fig.update_layout(
                title="<b>Year-over-Year Growth Rates</b>",
                xaxis_title="Year",
                yaxis_title="Growth Rate (%)",
                height=500,
                template='plotly_white',
                hovermode='x unified'
            )
            
            return fig
        except Exception as e:
            print(f"Could not create YoY growth analysis: {e}")
            return go.Figure()
    
    def create_production_source_breakdown(self) -> go.Figure:
        """Create production source breakdown pie chart"""
        try:
            source_totals = self.df_prod.groupby('siec')['value'].sum().nlargest(8)
            
            fig = go.Figure(data=[go.Pie(
                labels=source_totals.index,
                values=source_totals.values,
                hole=.3,
                hovertemplate='<b>%{label}</b><br>GWH: %{value:,.0f}<br>Share: %{percent}<extra></extra>'
            )])
            
            fig.update_layout(
                title="<b>Electricity Production by Source (Top 8)</b>",
                height=500,
                template='plotly_white'
            )
            
            return fig
        except Exception as e:
            print(f"Could not create production breakdown: {e}")
            return go.Figure()
    
    def create_emissions_by_source(self) -> go.Figure:
        """Create emissions breakdown by source"""
        try:
            source_totals = self.df_emis.groupby('src_crf')['value'].sum().nlargest(8)
            
            fig = go.Figure(data=[go.Bar(
                x=source_totals.index,
                y=source_totals.values,
                marker=dict(color='#d62728'),
                hovertemplate='<b>%{x}</b><br>MIO_T: %{y:,.1f}<extra></extra>'
            )])
            
            fig.update_layout(
                title="<b>Gas Emissions by Source Sector (Top 8)</b>",
                xaxis_title="Source Sector",
                yaxis_title="MIO_T",
                height=500,
                template='plotly_white',
                xaxis_tickangle=-45,
                margin=dict(b=100)
            )
            
            return fig
        except Exception as e:
            print(f"Could not create emissions by source: {e}")
            return go.Figure()
    
    def create_sector_comparison(self) -> go.Figure:
        """Create consumption sector comparison"""
        try:
            if 'sector' not in self.df_cons.columns:
                return go.Figure()
            
            latest_year = self.df_cons['year'].max()
            latest_data = self.df_cons[self.df_cons['year'] == latest_year]
            
            sector_totals = latest_data.groupby('sector')['value'].sum().sort_values(ascending=True)
            
            fig = go.Figure(data=[
                go.Bar(
                    y=sector_totals.index,
                    x=sector_totals.values,
                    orientation='h',
                    marker=dict(
                        color=sector_totals.values,
                        colorscale='Blues'
                    ),
                    hovertemplate='<b>%{y}</b><br>GWH: %{x:,.0f}<extra></extra>'
                )
            ])
            
            fig.update_layout(
                title=f"<b>Consumption by Sector ({latest_year})</b>",
                xaxis_title="GWH",
                yaxis_title="Sector",
                height=400,
                template='plotly_white'
            )
            
            return fig
        except Exception as e:
            print(f"Could not create sector comparison: {e}")
            return go.Figure()
    
    def get_key_metrics(self) -> dict:
        """Calculate key metrics for the dashboard"""
        metrics = {}
        
        try:
            # Renewable production
            renewables_sources = ['Wind', 'Solar', 'Hydro', 'Biomass']
            renewable_prod = self.df_prod[
                self.df_prod['siec'].isin(renewables_sources)
            ]['value'].sum()
            total_prod = self.df_prod['value'].sum()
            metrics['renewable_pct'] = (renewable_prod / total_prod * 100) if total_prod > 0 else 0
            
            # CO₂ emissions trend
            co2_data = self.df_emis[self.df_emis['airpol'] == 'CO2'].groupby('year')['value'].sum()
            if len(co2_data) >= 2:
                first_year_co2 = co2_data.iloc[0]
                last_year_co2 = co2_data.iloc[-1]
                metrics['co2_change_pct'] = ((last_year_co2 - first_year_co2) / first_year_co2 * 100)
            
            # Total consumption
            metrics['total_consumption'] = self.df_cons['value'].sum()
            
            # Data coverage
            metrics['years_covered'] = sorted(set(
                list(self.df_prod['year'].unique()) +
                list(self.df_cons['year'].unique()) +
                list(self.df_emis['year'].unique())
            ))
            
        except Exception as e:
            print(f"Warning: Could not calculate metrics: {e}")
        
        return metrics


if __name__ == "__main__":
    # Example usage
    print("🚀 Energy Transition Dashboard")
    print("="*70)
    print("\nTo use this dashboard in your notebook:")
    print("""
from pathlib import Path
import pandas as pd
from energy_transition_dashboard import EnergyTransitionDashboard

# Load data
df_prod = pd.read_csv("domains/production/data/processed/production_data_product.csv")
df_cons = pd.read_csv("domains/consumption/data/processed/consumption_data_product.csv")
df_emis = pd.read_csv("domains/emissions/data/processed/emissions_data_product.csv")

# Create dashboard
dashboard = EnergyTransitionDashboard(df_prod, df_cons, df_emis)

# Generate main dashboard
fig = dashboard.create_main_dashboard()
dashboard.save_dashboard()

# Display key metrics
metrics = dashboard.get_key_metrics()
print("Key Metrics:", metrics)

# Additional charts
renewable_chart = dashboard.create_renewable_penetration_chart()
renewable_chart.show()

sector_chart = dashboard.create_sector_comparison()
sector_chart.show()
    """)
    print("\n✅ Dashboard module ready to use!")

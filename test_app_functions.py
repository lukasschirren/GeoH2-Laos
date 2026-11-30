import unittest

import geopandas as gpd
import numpy as np
from geopandas.testing import assert_geodataframe_equal
from shapely.geometry import Polygon

from app_functions import (
    create_interactive_capacity_map,
    create_interactive_cost_map,
    get_cost_categories,
)


class InteractiveMapTests(unittest.TestCase):
    def setUp(self):
        self.cost_column = 'Vientiane trucking production cost'
        self.capacity_column = 'Vientiane trucking solar capacity'
        self.hexagons = gpd.GeoDataFrame(
            {
                self.cost_column: [3.0, 5.5, 12.0],
                self.capacity_column: [0.0, 50.0, 100.0],
                'Vientiane trucking wind capacity': [10.0, 20.0, 30.0],
                'Vientiane trucking hydro capacity': [10.0, 20.0, 30.0],
                'Vientiane trucking electrolyzer capacity': [10.0, 20.0, 30.0],
                'Vientiane trucking battery capacity': [10.0, 20.0, 30.0],
                'Vientiane trucking H2 storage capacity': [10.0, 20.0, 30.0],
            },
            geometry=[
                Polygon([(103, lat), (103.1, lat), (103.1, lat + 0.1)])
                for lat in [18.0, 18.2, 18.4]
            ],
            index=[2, 5, 9],
            crs='EPSG:4326',
        )

    def assert_map(self, fig):
        self.assertTrue(all(trace.type == 'choroplethmap' for trace in fig.data))
        self.assertEqual(fig.layout.map.style, 'carto-positron')
        self.assertEqual(fig.layout.map.center.to_plotly_json(), {'lat': 18, 'lon': 103})
        self.assertEqual(fig.layout.map.zoom, 5)
        for trace in fig.data:
            feature_ids = {feature['id'] for feature in trace.geojson['features']}
            self.assertTrue({str(location) for location in trace.locations} <= feature_ids)
        fig.to_json()

    def test_cost_map_preserves_categories_and_hover_data(self):
        original = self.hexagons.copy()
        fig = create_interactive_cost_map(self.hexagons, self.cost_column)

        self.assert_map(fig)
        self.assertEqual([trace.name for trace in fig.data], ['3-4', '5-6', '10+'])
        _, labels, colors = get_cost_categories()
        for trace, cost, location in zip(fig.data, [3.0, 5.5, 12.0], [2, 5, 9]):
            self.assertEqual(list(trace.locations), [location])
            self.assertEqual(trace.colorscale[0][1], colors[labels.index(trace.name)])
            self.assertEqual(trace.customdata[0][0], cost)
            self.assertIn('Production Cost [USD/kgH2]:</b> %{customdata[0]:.2f}', trace.hovertemplate)
            self.assertIn('H2 Storage Capacity [kg]:</b> %{customdata[6]:.2f}', trace.hovertemplate)
        assert_geodataframe_equal(self.hexagons, original)

    def test_capacity_map_masks_zeros_without_mutating_input(self):
        original = self.hexagons.copy()
        fig = create_interactive_capacity_map(self.hexagons, self.capacity_column, 0, 100)

        self.assert_map(fig)
        trace = fig.data[0]
        self.assertEqual(list(trace.locations), [2, 5, 9])
        self.assertTrue(np.isnan(trace.z[0]))
        np.testing.assert_array_equal(trace.z[1:], [50, 100])
        self.assertEqual(trace.marker.opacity, 0.7)
        self.assertEqual(fig.layout.coloraxis.cmin, 0)
        self.assertEqual(fig.layout.coloraxis.cmax, 100)
        assert_geodataframe_equal(self.hexagons, original)


if __name__ == '__main__':
    unittest.main()

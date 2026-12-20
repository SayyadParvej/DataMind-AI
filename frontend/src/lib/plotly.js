import Plotly from "plotly.js/lib/core";

import Scatter from "plotly.js/lib/scatter";
import Bar from "plotly.js/lib/bar";
import Histogram from "plotly.js/lib/histogram";
import Box from "plotly.js/lib/box";
import Heatmap from "plotly.js/lib/heatmap";

import createPlotlyComponent from "react-plotly.js/factory";

// Register only the trace types required by
// the DataMind AI visualization engine.
Plotly.register([
  Scatter,
  Bar,
  Histogram,
  Box,
  Heatmap,
]);

const Plot = createPlotlyComponent(Plotly);

export default Plot;
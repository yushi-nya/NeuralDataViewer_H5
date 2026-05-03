"""Matplotlib widgets and plotting routines used by the GUI."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from matplotlib import colormaps
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure

from .h5_loader import H5Data, TrialData
from .qt_compat import QVBoxLayout, QWidget
from .utils import target_key


class PlotWidget(QWidget):
    """A QWidget wrapper around a Matplotlib FigureCanvas."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.figure = Figure(figsize=(8, 6), tight_layout=True)
        self.canvas = FigureCanvas(self.figure)
        self.toolbar = NavigationToolbar(self.canvas, self)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas)
        self._trial_back_action = None
        self._trial_forward_action = None

    def bind_trial_navigation(self, previous_callback, next_callback) -> None:
        """Repurpose toolbar Back/Forward actions to switch neural trials."""
        for action in self.toolbar.actions():
            text = action.text().replace("&", "").strip().lower()
            if text == "back":
                self._trial_back_action = action
                self._replace_toolbar_action(action, previous_callback, "Previous trial")
            elif text == "forward":
                self._trial_forward_action = action
                self._replace_toolbar_action(action, next_callback, "Next trial")
        self.set_trial_navigation_enabled(False)

    @staticmethod
    def _replace_toolbar_action(action, callback, tooltip: str) -> None:
        """Disconnect matplotlib navigation history and connect a viewer callback."""
        try:
            action.triggered.disconnect()
        except TypeError:
            pass
        action.triggered.connect(callback)
        action.setToolTip(tooltip)
        action.setStatusTip(tooltip)

    def set_trial_navigation_enabled(
        self,
        enabled: bool,
        can_previous: bool = True,
        can_next: bool = True,
    ) -> None:
        """Enable or disable the toolbar trial navigation arrows."""
        if self._trial_back_action is not None:
            self._trial_back_action.setEnabled(enabled and can_previous)
        if self._trial_forward_action is not None:
            self._trial_forward_action.setEnabled(enabled and can_next)

    def clear(self) -> None:
        """Clear the figure and redraw the canvas."""
        self.figure.clear()
        self.canvas.draw_idle()

    def plot_trajectory(
        self,
        h5_data: H5Data,
        dt: float = 1.0,
        start_position: tuple[float, float] = (960.0, 540.0),
        path_scale: float = 2.0,
    ) -> None:
        """Plot velocity-integrated trajectories for every valid trial in a file."""
        self.figure.clear()
        ax = self.figure.add_subplot(111)

        unique_targets = sorted({target_key(trial.target) for trial in h5_data.trials})
        cmap = colormaps.get_cmap("tab20")
        color_map = {target: cmap(index % cmap.N) for index, target in enumerate(unique_targets)}
        labeled_targets: set[tuple[float, float]] = set()

        for trial in h5_data.trials:
            behavior = trial.behaviorAligned
            vx = behavior[:, 2]
            vy = behavior[:, 3]
            x = start_position[0] + np.cumsum(vx) * dt * path_scale
            y = start_position[1] + np.cumsum(vy) * dt * path_scale

            key = target_key(trial.target)
            label = f"target {key}" if key not in labeled_targets else None
            ax.plot(x, y, color=color_map[key], alpha=0.6, linewidth=1.0, label=label)
            labeled_targets.add(key)

        ax.scatter(
            start_position[0],
            start_position[1],
            color="black",
            s=36,
            marker="o",
            label="start (960, 540)" if len(unique_targets) <= 11 else None,
            zorder=4,
        )

        # Mark target coordinates once per target. These are reference positions, not integrated endpoints.
        for key in unique_targets:
            ax.scatter(key[0], key[1], color=color_map[key], s=30, marker="x", linewidths=1.5)

        file_name = Path(h5_data.file_path).name
        ax.set_title(f"{file_name} | trials: {len(h5_data.trials)}")
        ax.set_xlabel("X")
        ax.set_ylabel("Y")
        ax.axis("equal")
        ax.grid(True, alpha=0.25)

        if 0 < len(unique_targets) <= 12:
            ax.legend(loc="best", fontsize=8, framealpha=0.85)
        elif len(unique_targets) > 12:
            ax.text(
                0.01,
                0.99,
                f"{len(unique_targets)} targets; legend hidden",
                transform=ax.transAxes,
                va="top",
                ha="left",
                fontsize=9,
                bbox={"facecolor": "white", "alpha": 0.7, "edgecolor": "none"},
            )

        self.figure.tight_layout()
        self.canvas.draw_idle()

    def plot_neural(
        self,
        trial: TrialData,
        max_channels: int = 64,
        style: str = "offset",
    ) -> None:
        """Plot channel-offset neural activity and aligned velocity for one trial."""
        self.figure.clear()

        neural = trial.bActAligned
        behavior = trial.behaviorAligned
        time = np.arange(neural.shape[0])
        channel_count = min(neural.shape[1], max_channels)
        display_data = neural[:, :channel_count]

        if style == "heatmap":
            uses_manual_layout = True
            # Put the colorbar in its own GridSpec column so it does not shrink only
            # the upper axes; otherwise the heatmap and velocity x axes look misaligned.
            grid = self.figure.add_gridspec(
                2,
                2,
                height_ratios=[3, 1],
                width_ratios=[1, 0.035],
                wspace=0.03,
                hspace=0.12,
            )
            ax_neural = self.figure.add_subplot(grid[0, 0])
            ax_velocity = self.figure.add_subplot(grid[1, 0], sharex=ax_neural)
            colorbar_ax = self.figure.add_subplot(grid[0, 1])
            image = ax_neural.imshow(
                display_data.T,
                aspect="auto",
                origin="lower",
                interpolation="nearest",
                extent=[time[0], time[-1] if len(time) > 1 else time[0] + 1, -0.5, channel_count - 0.5],
            )
            self.figure.colorbar(image, cax=colorbar_ax, label="Activity")
            ax_neural.set_ylabel("Channel")
            ax_neural.set_title(
                f"{trial.name} | heatmap | showing {channel_count}/{neural.shape[1]} channels"
            )
        else:
            uses_manual_layout = False
            ax_neural, ax_velocity = self.figure.subplots(
                2,
                1,
                sharex=True,
                gridspec_kw={"height_ratios": [3, 1]},
            )
            data_range = np.nanpercentile(display_data, 95) - np.nanpercentile(display_data, 5)
            offset = max(float(data_range) * 1.2, 1.0)

            for channel in range(channel_count):
                ax_neural.plot(time, display_data[:, channel] + channel * offset, linewidth=0.8)

            tick_step = max(1, channel_count // 16)
            tick_channels = np.arange(0, channel_count, tick_step)
            ax_neural.set_yticks(tick_channels * offset)
            ax_neural.set_yticklabels([str(channel) for channel in tick_channels])
            ax_neural.set_ylabel("Channel")
            ax_neural.set_title(
                f"{trial.name} | EEG-style offset | showing {channel_count}/{neural.shape[1]} channels"
            )
            ax_neural.grid(True, axis="x", alpha=0.2)

        ax_velocity.plot(time, behavior[:, 2], label="vx", linewidth=1.0)
        ax_velocity.plot(time, behavior[:, 3], label="vy", linewidth=1.0)
        ax_velocity.set_xlabel("Time bin")
        ax_velocity.set_ylabel("Velocity")
        ax_velocity.legend(loc="best", fontsize=8)
        ax_velocity.grid(True, alpha=0.25)

        if uses_manual_layout:
            self.figure.subplots_adjust(left=0.08, right=0.95, top=0.92, bottom=0.1)
        else:
            self.figure.tight_layout()
        self.canvas.draw_idle()

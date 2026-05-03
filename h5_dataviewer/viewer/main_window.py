"""Main PyQt6 window and interaction logic."""

from __future__ import annotations

from pathlib import Path

from .h5_loader import H5Data, H5FormatError, load_h5_file
from .plot_widgets import PlotWidget
from .qt_compat import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    Qt,
    QVBoxLayout,
    QWidget,
)
from .utils import find_h5_files


class MainWindow(QMainWindow):
    """Main application window."""

    MODE_TRAJECTORY = "Trajectory / 行为轨迹"
    MODE_NEURAL = "Neural / 神经活动"
    NEURAL_STYLE_OFFSET = "EEG-style offset plot"
    NEURAL_STYLE_HEATMAP = "Heatmap"

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("H5 Neural Behavior DataViewer")
        self.resize(1280, 820)

        self.current_folder: Path | None = None
        self.current_file: Path | None = None
        self.current_data: H5Data | None = None
        self.h5_files: list[Path] = []

        self._build_ui()
        self._connect_signals()
        self._set_controls_enabled(False)
        self.statusBar().showMessage("Select a folder containing .h5 or .hdf5 files.")

    def _build_ui(self) -> None:
        """Create widgets and layout."""
        root = QWidget(self)
        self.setCentralWidget(root)

        root_layout = QVBoxLayout(root)

        top_bar = QHBoxLayout()
        self.select_folder_button = QPushButton("选择文件夹")
        self.reload_button = QPushButton("重新加载")
        self.mode_combo = QComboBox()
        self.mode_combo.addItems([self.MODE_TRAJECTORY, self.MODE_NEURAL])
        self.trial_label = QLabel("Trial:")
        self.trial_combo = QComboBox()
        self.neural_style_label = QLabel("Neural view:")
        self.neural_style_combo = QComboBox()
        self.neural_style_combo.addItems([self.NEURAL_STYLE_OFFSET, self.NEURAL_STYLE_HEATMAP])

        top_bar.addWidget(self.select_folder_button)
        top_bar.addWidget(self.reload_button)
        top_bar.addSpacing(16)
        top_bar.addWidget(QLabel("显示模式:"))
        top_bar.addWidget(self.mode_combo)
        top_bar.addSpacing(16)
        top_bar.addWidget(self.trial_label)
        top_bar.addWidget(self.trial_combo)
        top_bar.addSpacing(16)
        top_bar.addWidget(self.neural_style_label)
        top_bar.addWidget(self.neural_style_combo)
        top_bar.addStretch(1)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.file_list = QListWidget()
        self.file_list.setMinimumWidth(260)
        self.file_list.setMaximumWidth(420)
        self.plot_widget = PlotWidget()
        self.plot_widget.bind_trial_navigation(self.show_previous_trial, self.show_next_trial)

        splitter.addWidget(self.file_list)
        splitter.addWidget(self.plot_widget)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([320, 960])

        root_layout.addLayout(top_bar)
        root_layout.addWidget(splitter, stretch=1)

    def _connect_signals(self) -> None:
        """Wire Qt signals to handlers."""
        self.select_folder_button.clicked.connect(self.select_folder)
        self.reload_button.clicked.connect(self.reload_current_file)
        self.file_list.itemClicked.connect(self.on_file_clicked)
        self.mode_combo.currentTextChanged.connect(self.on_mode_changed)
        self.trial_combo.currentIndexChanged.connect(self.on_trial_changed)
        self.neural_style_combo.currentTextChanged.connect(self.on_neural_style_changed)

    def _set_controls_enabled(self, has_file: bool) -> None:
        """Enable controls that require a loaded file."""
        self.reload_button.setEnabled(has_file)
        self.mode_combo.setEnabled(has_file)
        is_neural = has_file and self.mode_combo.currentText() == self.MODE_NEURAL
        self.trial_combo.setEnabled(is_neural)
        self.trial_label.setEnabled(self.trial_combo.isEnabled())
        self.neural_style_combo.setEnabled(is_neural)
        self.neural_style_label.setEnabled(is_neural)
        self._update_trial_navigation_actions()

    def _update_trial_navigation_actions(self) -> None:
        """Keep toolbar Back/Forward trial navigation aligned with current mode."""
        enabled = (
            self.current_data is not None
            and self.mode_combo.currentText() == self.MODE_NEURAL
            and self.trial_combo.count() > 1
        )
        index = self.trial_combo.currentIndex()
        self.plot_widget.set_trial_navigation_enabled(
            enabled,
            can_previous=index > 0,
            can_next=0 <= index < self.trial_combo.count() - 1,
        )

    def select_folder(self) -> None:
        """Ask user for a folder and scan it for H5 files."""
        start_dir = str(self.current_folder) if self.current_folder else str(Path.cwd())
        folder = QFileDialog.getExistingDirectory(self, "选择包含 H5 文件的文件夹", start_dir)
        if not folder:
            return

        self.current_folder = Path(folder)
        self.scan_folder(self.current_folder)

    def scan_folder(self, folder: Path) -> None:
        """Populate the file list with H5/HDF5 files from folder."""
        self.h5_files = find_h5_files(folder)
        self.file_list.clear()
        self.current_file = None
        self.current_data = None
        self.trial_combo.clear()
        self.plot_widget.clear()

        for file_path in self.h5_files:
            item = QListWidgetItem(file_path.name)
            item.setData(Qt.ItemDataRole.UserRole, str(file_path))
            self.file_list.addItem(item)

        self._set_controls_enabled(False)
        if not self.h5_files:
            self.statusBar().showMessage(f"No .h5 or .hdf5 files found in {folder}.")
            QMessageBox.information(self, "No H5 files", "该文件夹下没有找到 .h5 或 .hdf5 文件。")
            return

        self.statusBar().showMessage(f"Found {len(self.h5_files)} H5 file(s) in {folder}.")

    def on_file_clicked(self, item: QListWidgetItem) -> None:
        """Load and display the selected file."""
        file_path = Path(item.data(Qt.ItemDataRole.UserRole))
        self.load_file(file_path)

    def load_file(self, file_path: Path) -> None:
        """Load H5 data and render the current mode."""
        try:
            data = load_h5_file(file_path)
        except (OSError, FileNotFoundError, H5FormatError, Exception) as exc:
            self.current_file = None
            self.current_data = None
            self.trial_combo.clear()
            self.plot_widget.clear()
            self._set_controls_enabled(False)
            QMessageBox.critical(self, "H5 load error", f"无法读取文件:\n{file_path}\n\n{exc}")
            self.statusBar().showMessage(f"Failed to load {file_path.name}: {exc}")
            return

        self.current_file = file_path
        self.current_data = data
        self._populate_trial_combo(data)
        self._set_controls_enabled(True)

        if data.warnings:
            warning = f"Loaded with {len(data.warnings)} skipped/format warning(s)."
            self.statusBar().showMessage(f"{file_path.name} | {len(data.trials)} trials | {warning}")
        else:
            self.statusBar().showMessage(f"{file_path.name} | {len(data.trials)} trials loaded.")

        self.redraw()

    def _populate_trial_combo(self, data: H5Data) -> None:
        """Fill trial selector without triggering unnecessary redraws."""
        self.trial_combo.blockSignals(True)
        self.trial_combo.clear()
        for trial in data.trials:
            self.trial_combo.addItem(trial.name)
        self.trial_combo.setCurrentIndex(0 if data.trials else -1)
        self.trial_combo.blockSignals(False)

    def reload_current_file(self) -> None:
        """Reload the selected H5 file from disk."""
        if self.current_file is None:
            return
        self.load_file(self.current_file)

    def on_mode_changed(self) -> None:
        """Handle Trajectory/Neural mode changes."""
        self._set_controls_enabled(self.current_data is not None)
        self.redraw()

    def on_trial_changed(self) -> None:
        """Handle trial selection changes in Neural mode."""
        self._update_trial_navigation_actions()
        if self.mode_combo.currentText() == self.MODE_NEURAL:
            self.redraw()

    def on_neural_style_changed(self) -> None:
        """Handle Neural display style changes."""
        if self.mode_combo.currentText() == self.MODE_NEURAL:
            self.redraw()

    def show_previous_trial(self) -> None:
        """Switch Neural view to the previous trial using the toolbar back arrow."""
        if self.current_data is None or self.mode_combo.currentText() != self.MODE_NEURAL:
            return
        index = self.trial_combo.currentIndex()
        if index > 0:
            self.trial_combo.setCurrentIndex(index - 1)

    def show_next_trial(self) -> None:
        """Switch Neural view to the next trial using the toolbar forward arrow."""
        if self.current_data is None or self.mode_combo.currentText() != self.MODE_NEURAL:
            return
        index = self.trial_combo.currentIndex()
        if 0 <= index < self.trial_combo.count() - 1:
            self.trial_combo.setCurrentIndex(index + 1)

    def redraw(self) -> None:
        """Redraw the plot for the current file, mode, and trial."""
        if self.current_data is None:
            return

        mode = self.mode_combo.currentText()
        if mode == self.MODE_TRAJECTORY:
            self.plot_widget.plot_trajectory(self.current_data)
            self._update_trial_navigation_actions()
            self.statusBar().showMessage(
                f"{Path(self.current_data.file_path).name} | trials: {len(self.current_data.trials)} | "
                f"mode: Trajectory"
            )
            return

        index = self.trial_combo.currentIndex()
        if index < 0 or index >= len(self.current_data.trials):
            return
        trial = self.current_data.trials[index]
        style = "heatmap" if self.neural_style_combo.currentText() == self.NEURAL_STYLE_HEATMAP else "offset"
        self.plot_widget.plot_neural(trial, style=style)
        self._update_trial_navigation_actions()
        self.statusBar().showMessage(
            f"{Path(self.current_data.file_path).name} | trials: {len(self.current_data.trials)} | "
            f"mode: Neural | trial: {trial.name} | view: {self.neural_style_combo.currentText()}"
        )

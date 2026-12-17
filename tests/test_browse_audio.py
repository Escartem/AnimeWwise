import os
import tempfile
import unittest
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5.QtCore import QPoint, Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QTreeWidget

from app import AnimeWwise, SeekSlider
from extract import WwiseExtract


class BrowseHarness:
	def __init__(self):
		self.treeWidget = QTreeWidget()

	displaySize = AnimeWwise.displaySize
	computeFolderSize = AnimeWwise.computeFolderSize
	addItems = AnimeWwise.addItems
	getSelectedAudio = AnimeWwise.getSelectedAudio
	updateAudioPreview = AnimeWwise.updateAudioPreview


class BrowseAudioTests(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		cls.application = QApplication.instance() or QApplication([])

	def test_selected_audio_metadata_matches_duplicate_filename(self):
		first_file = {
			"source": "first.pck",
			"offset": 10,
			"size": 20,
			"original_name": "first.wem",
			"metadata": {"duration": 1.0}
		}
		second_file = {
			"source": "second.pck",
			"offset": 30,
			"size": 40,
			"original_name": "second.wem",
			"metadata": {"duration": 2.0}
		}
		harness = BrowseHarness()
		AnimeWwise.addItems(harness, None, {
			"folders": {
				"first": {"folders": {}, "files": [["same.wem", first_file]]},
				"second": {"folders": {}, "files": [["same.wem", second_file]]}
			},
			"files": []
		})
		selected_item = harness.treeWidget.topLevelItem(1).child(0)
		harness.treeWidget.setCurrentItem(selected_item)

		self.assertEqual(
			AnimeWwise.getSelectedAudio(harness),
			{
				"name": "same.wem",
				"path": ["second"],
				"source": "second.pck",
				"offset": 30,
				"size": 40,
				"original_name": "second.wem"
			}
		)

	def test_direct_audio_extraction_does_not_emit_stale_progress_callback(self):
		class AllocatorStub:
			def load_file(self, path, name):
				pass

			def read_at(self, source, offset, size):
				return b"RIFFtest"

			def unload_file(self, name):
				pass

			def free_mem(self):
				pass

		extractor = WwiseExtract()
		extractor.allocator = AllocatorStub()
		extractor.progress = lambda progress: self.fail("stale progress callback was emitted")
		extractor.steps = 1
		selected_file = {
			"name": "sound.wem",
			"path": [],
			"source": "audio.pck",
			"offset": 4,
			"size": 8,
			"original_name": "sound.wem"
		}

		with tempfile.TemporaryDirectory() as directory:
			extractor.extract_wem(".", [selected_file], directory)
			with open(os.path.join(directory, "sound.wem"), "rb") as extracted:
				self.assertEqual(extracted.read(), b"RIFFtest")

	def test_replaying_loaded_audio_starts_at_slider_position(self):
		class PlayerStub:
			def __init__(self):
				self.position = None
				self.played = False

			def duration(self):
				return 10000

			def setPosition(self, position):
				self.position = position

			def play(self):
				self.played = True

		class SliderStub:
			def value(self):
				return 4200

		file_meta = {
			"source": "audio.pck",
			"offset": 4,
			"size": 8,
			"original_name": "sound.wem",
			"metadata": {"duration": 1.0}
		}
		harness = BrowseHarness()
		AnimeWwise.addItems(harness, None, {"folders": {}, "files": [["sound.wem", file_meta]]})
		harness.treeWidget.setCurrentItem(harness.treeWidget.topLevelItem(0))
		harness.audioPlayer = PlayerStub()
		harness.playbackSlider = SliderStub()
		harness.playingAudioKey = ("audio.pck", 4, 8)

		AnimeWwise.playSelectedAudio(harness)

		self.assertEqual(harness.audioPlayer.position, 4200)
		self.assertTrue(harness.audioPlayer.played)

	def test_selecting_another_file_stops_playback_and_resets_slider(self):
		file_meta = {
			"source": "audio.pck",
			"offset": 20,
			"size": 8,
			"original_name": "next.wem",
			"metadata": {
				"duration": 1.0,
				"channels": 2,
				"sampleRate": 44100,
				"avgBitrate": 128,
				"codecDisplay": "Wwise",
				"layoutType": "standard"
			}
		}
		harness = BrowseHarness()
		AnimeWwise.addItems(harness, None, {"folders": {}, "files": [["next.wem", file_meta]]})
		harness.audioInfoLabel = Mock()
		harness.playButton = Mock()
		harness.playingAudioKey = ("audio.pck", 4, 8)
		harness.pendingAudioKey = None
		harness.stopAudioPlayback = Mock()
		harness.releaseAudioPlayback = Mock()
		harness.resetPlaybackSlider = Mock()

		AnimeWwise.updateAudioPreview(harness, harness.treeWidget.topLevelItem(0), 0)

		harness.stopAudioPlayback.assert_called_once_with()
		harness.releaseAudioPlayback.assert_called_once_with()
		harness.resetPlaybackSlider.assert_called_once_with()

	def test_clicking_slider_track_seeks_to_clicked_position(self):
		slider = SeekSlider(Qt.Horizontal)
		slider.setRange(0, 1000)
		slider.resize(300, 30)
		requested_positions = []
		slider.seekRequested.connect(requested_positions.append)
		slider.show()
		self.application.processEvents()

		QTest.mouseClick(slider, Qt.LeftButton, pos=QPoint(225, 15))

		self.assertGreater(slider.value(), 500)
		self.assertEqual(requested_positions, [slider.value()])
		slider.close()


if __name__ == "__main__":
	unittest.main()

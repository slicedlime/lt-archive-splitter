import unittest

from segment import Segment


class TestSegment(unittest.TestCase):

    def assertSegment(
        self, s: Segment, expected_filename: str, expected_start: int | None,
        expected_end: int | None,
    ) -> None:
        self.assertEqual(expected_filename, s.filename)
        if expected_start is None:
            self.assertFalse(s.trim_start())
        else:
            self.assertTrue(s.trim_start())
            self.assertEqual(expected_start / 60.0, s.start_time(60))

        if expected_end is None:
            self.assertFalse(s.trim_end())
        else:
            self.assertTrue(s.trim_end())
            self.assertEqual(expected_end / 60.0, s.end_time(60))

    def test_plain(self):
        self.assertSegment(Segment('filename.mp4'), 'filename.mp4', None, None)

    def test_full(self):
        self.assertSegment(Segment('file.name.mp4[*-*]'), 'file.name.mp4', None, None)

    def test_start(self):
        self.assertSegment(
            Segment('file_name.mp4[01:23:45:25-*]'), 'file_name.mp4',
            1 * 60 * 60 * 60 + 23 * 60 * 60 + 45 * 60 + 25, None,
        )

def test_end(self):
    self.assertSegment(
        Segment('file-name.mp4[*-01:23:45:25]'), 'file-name.mp4', None,
        1 * 60 * 60 * 60 + 23 * 60 * 60 + 45 * 60 + 25,
    )

    def test_both(self):
        self.assertSegment(
            Segment('filename1.mp4[00:01:02:03-01:23:45:25]'), 'filename1.mp4',
            1 * 60 * 60 + 2 * 60 + 3, 1 * 60 * 60 * 60 + 23 * 60 * 60 + 45 * 60 + 25,
        )

    def test_frame_rate(self):
        s = Segment('a.mp4[00:01:15-*]')
        self.assertTrue(s.start_time(30), 45)

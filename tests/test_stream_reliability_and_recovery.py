"""
Regression & Reliability Tests for Stream Disconnection, Header Unpacking,
Epoch Guarding, and Reconnection Recovery.
"""

import os
import sys
import struct
import time
import unittest
import cv2
import numpy as np
from starlette.testclient import TestClient

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.main import (
    app,
    edge_tracker,
    EdgeStreamState,
    _unpack_edge_binary_frame,
)


def _make_valid_jpeg(w: int = 320, h: int = 240) -> bytes:
    img = np.full((h, w, 3), 120, dtype=np.uint8)
    ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
    assert ok
    return buf.tobytes()


class TestStreamReliabilityAndRecovery(unittest.TestCase):
    def test_header_containing_ff_d8_at_offset_32_does_not_crash(self):
        """
        Reproduces the exact production crash at 21:56:17:
        When the 34-byte header contains JPEG SOI bytes (0xFF 0xD8) at offset 32
        (e.g. cap_seq = 0x0000FFD8 = 65496), unpacking must NOT fail with
        'unpack requires a buffer of 30 bytes' and must extract exact fields.
        """
        jpeg = _make_valid_jpeg()
        seq_id = 59563
        capture_ts = 1797969377.45
        encode_dur_ms = 6.2
        width, height, flags = 640, 480, 0x01
        clock_offset = -1.52
        # Bottom two bytes of cap_seq (bytes 32..34 of header) are literally 0xFF 0xD8!
        cap_seq = 0x0000FFD8

        hdr = struct.pack(
            "!IdfHHHdI",
            seq_id,
            capture_ts,
            encode_dur_ms,
            width,
            height,
            flags,
            clock_offset,
            cap_seq,
        )
        self.assertEqual(len(hdr), 34)
        self.assertEqual(hdr[32:34], b"\xff\xd8")

        packet = hdr + jpeg
        out = _unpack_edge_binary_frame(packet, time.time(), fallback_seq=1)
        u_seq, u_ts, u_enc, u_w, u_h, u_flags, u_off, u_cap, u_jpeg = out
        self.assertEqual(u_seq, seq_id)
        self.assertEqual(u_cap, cap_seq)
        self.assertEqual((u_w, u_h), (640, 480))
        self.assertTrue(u_jpeg.startswith(b"\xff\xd8"))
        self.assertEqual(u_jpeg, jpeg)

    def test_header_containing_ff_d8_anywhere_in_first_34_bytes(self):
        """Verifies 0xFF 0xD8 inside seq_id or other fields never corrupts 34-byte unpacking."""
        jpeg = _make_valid_jpeg()
        hdr = struct.pack("!IdfHHHdI", 0x00FFD801, time.time(), 5.0, 640, 480, 0x01, 0.0, 65500)
        u_seq, _, _, u_w, u_h, _, _, u_cap, u_jpeg = _unpack_edge_binary_frame(hdr + jpeg, time.time(), 1)
        self.assertEqual(u_seq, 0x00FFD801)
        self.assertEqual(u_cap, 65500)
        self.assertEqual((u_w, u_h), (640, 480))
        self.assertEqual(u_jpeg, jpeg)

    def test_stale_epoch_frame_cannot_revive_disconnected_state(self):
        """
        Reproduces the 21:56:17.498 bug where an in-flight MediaPipe frame completed
        after disconnect and flipped state back to receiving_frames.
        """
        jpeg = _make_valid_jpeg()
        edge_tracker.on_connect("192.168.1.110")
        old_epoch = edge_tracker.connection_epoch
        edge_tracker.on_frame_relayed(100, 640, 480, jpeg, epoch=old_epoch)
        self.assertEqual(edge_tracker.state, EdgeStreamState.RECEIVING_FRAMES)

        # Simulate unexpected disconnect
        edge_tracker.on_disconnect("192.168.1.110", unexpected=True)
        self.assertEqual(edge_tracker.state, EdgeStreamState.RECONNECTING)
        self.assertFalse(edge_tracker.is_connected)

        # Late in-flight frame from old_epoch finishes MediaPipe 20ms later
        edge_tracker.on_frame_decoded(100, 640, 480, jpeg, epoch=old_epoch)
        edge_tracker.on_frame_relayed(101, 640, 480, jpeg, epoch=old_epoch)
        # State MUST remain RECONNECTING, never flipped back to RECEIVING_FRAMES
        self.assertEqual(edge_tracker.state, EdgeStreamState.RECONNECTING)

    def test_websocket_survives_ff_d8_header_and_reconnects_cleanly(self):
        """End-to-end WebSocket test sending the exact crash-triggering 0xFF 0xD8 header."""
        jpeg = _make_valid_jpeg()
        hdr = struct.pack("!IdfHHHdI", 59563, time.time(), 5.0, 640, 480, 0x01, -1.5, 0x0000FFD8)
        client = TestClient(app)

        with client.websocket_connect("/ws/stream") as ws:
            handshake = ws.receive_json()
            self.assertEqual(handshake["type"], "connected")

            ws.send_bytes(hdr + jpeg)
            got_ack = False
            for _ in range(6):
                msg = ws.receive_json()
                if msg.get("type") == "frame_ack" and msg.get("seq_id") == 59563:
                    got_ack = True
                    break
            self.assertTrue(got_ack, "Server must ACK frame with 0xFF 0xD8 inside header without disconnecting")

            # Send a subsequent frame to prove connection stayed alive
            hdr2 = struct.pack("!IdfHHHdI", 59564, time.time(), 5.0, 640, 480, 0x01, -1.5, 0x0000FFD9)
            ws.send_bytes(hdr2 + jpeg)
            got_ack2 = False
            for _ in range(6):
                msg = ws.receive_json()
                if msg.get("type") == "frame_ack" and msg.get("seq_id") == 59564:
                    got_ack2 = True
                    break
            self.assertTrue(got_ack2, "Subsequent frame after 0xFF 0xD8 header must succeed")


if __name__ == "__main__":
    unittest.main()

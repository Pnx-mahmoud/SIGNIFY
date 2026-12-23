"""
Unit & Integration Tests for Full-FOV Sensor Mode Selection, Aspect-Ratio Preservation,
Python 3.9-3.14 Annotation Compatibility, Safe Rollback on Picamera2 Errors, and Frontend 4:3 Alignment.
"""

import ast
import builtins
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient

import rpi_edge_streamer as edge_mod
from app.main import BASE_DIR, app, edge_tracker
from rpi_edge_streamer import (
    EdgeCameraStreamer,
    _compute_crop_coverage_pct,
    _infer_native_sensor_size,
    _lookup_sensor_fov_spec,
    _resolve_safe_scaler_crop,
    _resolve_target_resolutions_for_sensor,
    _select_full_fov_sensor_candidates,
    compute_crop_zoom_factor,
)


class TestCameraGeometryAndAspectRatio(unittest.TestCase):
    def test_edge_modules_have_valid_eager_annotations_for_python39_to_311(self):
        project_root = Path(BASE_DIR).parent
        for fname in ("rpi_edge_streamer.py", "signify_config.py"):
            src = (project_root / fname).read_text(encoding="utf-8")
            tree = ast.parse(src)
            has_future = any(isinstance(n, ast.ImportFrom) and n.module == "__future__" for n in tree.body[:5])
            self.assertTrue(has_future, f"{fname} must enable 'from __future__ import annotations'")

            defined = set(dir(builtins))
            for n in tree.body:
                if isinstance(n, ast.Import):
                    for a in n.names:
                        defined.add(a.asname or a.name.split(".")[0])
                elif isinstance(n, ast.ImportFrom):
                    for a in n.names:
                        defined.add(a.asname or a.name)
                elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    defined.add(n.name)
                elif isinstance(n, ast.Assign):
                    for t in n.targets:
                        if isinstance(t, ast.Name):
                            defined.add(t.id)

            missing = []
            for node in ast.walk(tree):
                ann = getattr(node, "annotation", None) or getattr(node, "returns", None)
                if ann is not None:
                    for sub in ast.walk(ann):
                        if isinstance(sub, ast.Name) and sub.id not in defined:
                            missing.append((getattr(node, "lineno", 0), sub.id))
            self.assertEqual(missing, [], f"{fname} contains unimported annotations: {missing}")

    def test_imx219_prefers_full_fov_binned_mode_and_raw_fallback(self):
        imx219_modes = [
            {"size": (640, 480), "fps": 90.0, "crop_limits": (1000, 752, 1280, 960)},
            {"size": (1640, 1232), "fps": 30.0, "crop_limits": (0, 0, 3280, 2464)},
            {"size": (1920, 1080), "fps": 30.0, "crop_limits": (680, 692, 1920, 1080)},
            {"size": (3280, 2464), "fps": 15.0, "crop_limits": (0, 0, 3280, 2464)},
        ]
        cands = _select_full_fov_sensor_candidates(
            sensor_modes=imx219_modes,
            pixel_array=(3280, 2464),
            target_w=640,
            target_h=480,
            target_fps=20,
        )
        top_label, top_kwargs, top_crop = cands[0]
        self.assertEqual(top_kwargs, {"sensor": {"output_size": (1640, 1232)}})
        self.assertEqual(top_crop, (0, 0, 3280, 2464))
        self.assertIn("100% FOV", top_label)
        self.assertEqual(cands[1][1], {"raw": {"size": (1640, 1232)}})
        self.assertEqual(compute_crop_zoom_factor((3280, 2464), top_crop), 1.0)
        self.assertEqual(_compute_crop_coverage_pct((3280, 2464), top_crop), 100.0)
        self.assertAlmostEqual(compute_crop_zoom_factor((3280, 2464), (1000, 752, 1280, 960)), 2.56, places=2)
        self.assertAlmostEqual(_compute_crop_coverage_pct((3280, 2464), (1000, 752, 1280, 960)), 15.2, places=1)

        # Simulate real Pi OS where PixelArraySize is missing and ScalerCropMaximum=(0,0,0,0) pre-configure
        inferred = _infer_native_sensor_size({"ScalerCropMaximum": [0, 0, 0, 0]}, imx219_modes)
        self.assertEqual(inferred, (3280, 2464))
        cands_no_props = _select_full_fov_sensor_candidates(
            sensor_modes=imx219_modes,
            pixel_array=None,
            target_w=640,
            target_h=480,
            target_fps=20,
        )
        self.assertEqual(cands_no_props[0][1], {"sensor": {"output_size": (1640, 1232)}})

    def test_ov5647_and_imx708_full_fov_and_safe_resolution_default(self):
        ov5647_modes = [
            {"size": (640, 480), "fps": 58.9, "crop_limits": (16, 0, 2560, 1920)},
            {"size": (1296, 972), "fps": 46.3, "crop_limits": (0, 0, 2592, 1944)},
            {"size": (2592, 1944), "fps": 15.6, "crop_limits": (0, 0, 2592, 1944)},
        ]
        cands_v1 = _select_full_fov_sensor_candidates(ov5647_modes, (2592, 1944), 640, 480, 20)
        self.assertEqual(cands_v1[0][1], {"sensor": {"output_size": (1296, 972)}})
        self.assertEqual(_resolve_target_resolutions_for_sensor((3280, 2464), 640, 480)[0], (640, 480))

        # Default keeps requested 640x480 first even on 16:9 sensors; opt-in enables 768x432
        self.assertEqual(_resolve_target_resolutions_for_sensor((4608, 2592), 640, 480, preserve_native_aspect=False)[0], (640, 480))
        res_v3 = _resolve_target_resolutions_for_sensor((4608, 2592), 640, 480, preserve_native_aspect=True)
        self.assertEqual(res_v3[0], (768, 432))

        imx708_modes = [
            {"size": (1536, 864), "fps": 120.0, "crop_limits": (768, 432, 3072, 1728)},
            {"size": (2304, 1296), "fps": 56.0, "crop_limits": (0, 0, 4608, 2592)},
            {"size": (4608, 2592), "fps": 14.3, "crop_limits": (0, 0, 4608, 2592)},
        ]
        cands_v3 = _select_full_fov_sensor_candidates(imx708_modes, (4608, 2592), res_v3[0][0], res_v3[0][1], 20)
        self.assertEqual(cands_v3[0][1], {"sensor": {"output_size": (2304, 1296)}})
        self.assertEqual(cands_v3[0][2], (0, 0, 4608, 2592))
        self.assertEqual(_lookup_sensor_fov_spec("imx219")["hfov_deg"], 62.2)

    def test_safe_scaler_crop_clamping(self):
        controls = {"ScalerCrop": ((0, 0, 128, 128), (0, 0, 3280, 2464), (1000, 752, 1280, 960))}
        crop = _resolve_safe_scaler_crop(controls, (0, 0, 3280, 2464), (0, 0, 3280, 2464), (3280, 2464))
        self.assertEqual(crop, (0, 0, 3280, 2464))
        cropped_ctrl = {"ScalerCrop": ((0, 0, 128, 128), (1000, 752, 1280, 960), (1000, 752, 1280, 960))}
        clamped = _resolve_safe_scaler_crop(cropped_ctrl, (0, 0, 3280, 2464), (0, 0, 3280, 2464), (3280, 2464))
        self.assertEqual(clamped, (1000, 752, 1280, 960))

    def test_picamera2_init_reverts_cleanly_to_working_standard_on_fov_failure(self):
        class _FakePicamera2:
            instances = 0

            def __init__(self):
                _FakePicamera2.instances += 1
                self.camera_properties = {
                    "Model": "imx219",
                    "PixelArraySize": (3280, 2464),
                    "ScalerCropMaximum": (0, 0, 3280, 2464),
                }
                self.sensor_modes = [
                    {"size": (640, 480), "fps": 90.0, "crop_limits": (1000, 752, 1280, 960)},
                    {"size": (1640, 1232), "fps": 30.0, "crop_limits": (0, 0, 3280, 2464)},
                ]
                self.camera_controls = {
                    "ScalerCrop": ((0, 0, 128, 128), (0, 0, 3280, 2464), (0, 0, 3280, 2464)),
                    "Brightness": (-1.0, 1.0, 0.0),
                }
                self.cfg = {}

            def create_video_configuration(self, **kwargs):
                self.cfg = dict(kwargs)
                return self.cfg

            def configure(self, cfg):
                # Force both sensor= and raw= to fail so rollback to standard must succeed!
                if "sensor" in cfg or "raw" in cfg:
                    raise RuntimeError("Simulated unsupported sensor mode")

            def start(self):
                pass

            def stop(self):
                pass

            def close(self):
                pass

            def set_controls(self, ctrls):
                pass

            def capture_array(self):
                return np.zeros((480, 640, 3), dtype=np.uint8)

            def capture_metadata(self):
                return {"ScalerCrop": (1000, 752, 1280, 960)}

        streamer = EdgeCameraStreamer(server_url="ws://127.0.0.1:8000/ws/stream", allow_loopback=True)
        try:
            with patch.object(edge_mod, "HAS_PICAMERA2", True), \
                 patch.object(edge_mod, "Picamera2", _FakePicamera2, create=True), \
                 patch("time.sleep", return_value=None):
                streamer.initialize_camera()
            self.assertIn("standard", streamer.camera_type)
            self.assertEqual((streamer.width, streamer.height), (640, 480))
            self.assertEqual(streamer.camera_geometry.get("scaler_crop"), [1000, 752, 1280, 960])
        finally:
            streamer.close()

    def test_frontend_stage_enforces_exact_aspect_and_contain_center(self):
        app_dir = Path(BASE_DIR)
        html_text = (app_dir / "templates" / "index.html").read_text(encoding="utf-8")
        css_text = (app_dir / "static" / "css" / "styles.css").read_text(encoding="utf-8")
        js_text = (app_dir / "static" / "js" / "app.js").read_text(encoding="utf-8")

        self.assertIn('id="camera-stage" class="camera-stage-frame', html_text)
        self.assertIn('id="trans-camera-stage" class="camera-stage-frame', html_text)
        self.assertIn("aspect-video", html_text)
        self.assertNotIn('id="camera-stage" class="relative w-full', html_text)
        self.assertNotIn('id="trans-camera-stage" class="relative w-full', html_text)
        self.assertIn("object-contain object-center", html_text)

        self.assertIn(".camera-stage-frame", css_text)
        self.assertIn("calc(var(--stage-max-h", css_text)
        self.assertIn("aspect-ratio: 16 / 9;", css_text)
        self.assertIn("object-position: center center;", css_text)

        self.assertIn("_syncCameraStageAspectRatio", js_text)
        self.assertIn("_initStageResizeObserver", js_text)
        self.assertIn("[DIM_AUDIT]", js_text)

    def test_server_fov_and_update_routes(self):
        edge_tracker.on_frame_decoded(101, 640, 480, b"\xff\xd8\xff\xd9")
        edge_tracker.record_telemetry({
            "cpu_percent": 11.0,
            "captured_seq_id": 101,
            "camera_geometry": {
                "native_sensor": "3280x2464",
                "sensor_mode": "1640x1232 (100% FOV, 30fps)",
                "scaler_crop": [0, 0, 3280, 2464],
                "crop_zoom_factor": 1.0,
                "fov_coverage_pct": 100.0,
                "picam2_output": "640x480",
                "jpeg_frame": "640x480",
            },
        })
        client = TestClient(app)
        resp = client.get("/api/camera/sources")
        self.assertEqual(resp.status_code, 200)
        edge = next(s for s in resp.json()["sources"] if s["id"] == "rpi_edge")
        self.assertAlmostEqual(edge["aspect_ratio"], 1.3333, places=3)
        self.assertEqual(edge["camera_geometry"]["crop_zoom_factor"], 1.0)
        self.assertEqual(edge["camera_geometry"]["server_decoded"], "640x480")

        fov_resp = client.get("/api/camera/fov")
        self.assertEqual(fov_resp.status_code, 200)
        fov_data = fov_resp.json()
        self.assertTrue(fov_data["edge_streamer_updated"])
        self.assertEqual(fov_data["camera_geometry"]["fov_coverage_pct"], 100.0)

        upd_resp = client.get("/update_rpi.sh")
        self.assertEqual(upd_resp.status_code, 200)
        self.assertIn("EDGE_IMPORTS_OK", upd_resp.text)


if __name__ == "__main__":
    unittest.main()

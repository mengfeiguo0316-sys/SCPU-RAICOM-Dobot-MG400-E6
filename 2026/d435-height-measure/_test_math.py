"""Test CalibrationMath: stand-alone unit tests."""
import numpy as np
import cv2

# ================================================================
# Copy of CalibrationMath class from D435.py (pure math, no Qt)
# ================================================================
class CalibrationMath:
    _euler_convention = 'sxyz'

    CONVENTION_MAP = {
        'sxyz':  (['z','y','x'], False),
        'sxzy':  (['y','z','x'], False),
        'syxz':  (['z','x','y'], False),
        'syzx':  (['x','z','y'], False),
        'szxy':  (['y','x','z'], False),
        'szyx':  (['x','y','z'], False),
        'rzyx':  (['x','y','z'], True),
        'rxyz':  (['z','y','x'], True),
        'rzyz':  (['z','y','z'], True),
    }

    @staticmethod
    def euler_to_rotation_matrix(rx_deg, ry_deg, rz_deg, convention=None):
        if convention is None:
            convention = CalibrationMath._euler_convention
        conv_lower = convention.lower()
        if conv_lower not in CalibrationMath.CONVENTION_MAP:
            raise ValueError(f"Unknown convention '{convention}'")
        axis_order, is_intrinsic = CalibrationMath.CONVENTION_MAP[conv_lower]
        rx, ry, rz = np.radians(rx_deg), np.radians(ry_deg), np.radians(rz_deg)
        def rot_x(a): return np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
        def rot_y(a): return np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])
        def rot_z(a): return np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
        rot_map = {'x': rot_x, 'y': rot_y, 'z': rot_z}
        R = np.eye(3)
        if is_intrinsic:
            for axis in axis_order:
                R = R @ rot_map[axis]({'x': rx, 'y': ry, 'z': rz}[axis])
        else:
            for axis in reversed(axis_order):
                R = rot_map[axis]({'x': rx, 'y': ry, 'z': rz}[axis]) @ R
        return R

    @staticmethod
    def rotation_matrix_to_euler(R, convention=None):
        sy = np.sqrt(R[0,0]**2 + R[1,0]**2)
        singular = sy < 1e-6
        if not singular:
            rx = np.arctan2(R[2,1], R[2,2])
            ry = np.arctan2(-R[2,0], sy)
            rz = np.arctan2(R[1,0], R[0,0])
        else:
            rx = np.arctan2(-R[1,2], R[1,1])
            ry = np.arctan2(-R[2,0], sy)
            rz = 0
        return np.array([np.degrees(rx), np.degrees(ry), np.degrees(rz)])

    @staticmethod
    def rodrigues_to_matrix(rvec, tvec=None):
        R, _ = cv2.Rodrigues(np.asarray(rvec, dtype=np.float64).reshape(3, 1))
        t = np.zeros((3, 1)) if tvec is None else np.asarray(tvec, dtype=np.float64).reshape(3, 1)
        T = np.eye(4)
        T[:3, :3] = R
        T[:3, 3:4] = t
        return T

    @staticmethod
    def homogeneous_matrix(R, t):
        T = np.eye(4)
        T[:3, :3] = np.asarray(R, dtype=np.float64).reshape(3, 3)
        T[:3, 3] = np.asarray(t, dtype=np.float64).ravel()[:3]
        return T

    @staticmethod
    def decompose_homogeneous(T):
        return T[:3, :3].copy(), T[:3, 3].copy()

    @staticmethod
    def transform_point(T, point):
        p_h = np.ones(4)
        p_h[:3] = np.asarray(point, dtype=np.float64).ravel()[:3]
        result = T @ p_h
        return result[:3]

    @staticmethod
    def skew(v):
        return np.array([[0, -v[2], v[1]],
                         [v[2], 0, -v[0]],
                         [-v[1], v[0], 0]])

    @staticmethod
    def rodrigues_axis_angle(R):
        rvec, _ = cv2.Rodrigues(R)
        theta = np.linalg.norm(rvec)
        if theta < 1e-10:
            return np.array([0., 0., 1.]), 0.0
        return (rvec / theta).ravel(), theta

    @staticmethod
    def tsai_hand_eye_calibration(R_gripper2base, t_gripper2base,
                                  R_target2cam, t_target2cam):
        N = len(R_gripper2base)
        if N < 2:
            raise ValueError(f"Need at least 2 pairs, got {N}")

        M, b = [], []
        for i in range(N - 1):
            R_A_i = np.asarray(R_gripper2base[i], dtype=np.float64).reshape(3, 3)
            R_A_j = np.asarray(R_gripper2base[i + 1], dtype=np.float64).reshape(3, 3)
            R_B_i = np.asarray(R_target2cam[i], dtype=np.float64).reshape(3, 3)
            R_B_j = np.asarray(R_target2cam[i + 1], dtype=np.float64).reshape(3, 3)

            # A_j^{-1} @ A_i @ X = X @ B_j^{-1} @ B_i
            # R_A_rel = R_A_j^T @ R_A_i,  R_B_rel = R_B_j^T @ R_B_i
            R_A_ij = R_A_j.T @ R_A_i
            R_B_ij = R_B_j.T @ R_B_i

            Pg_axis, theta_g = CalibrationMath.rodrigues_axis_angle(R_A_ij)
            Pc_axis, theta_c = CalibrationMath.rodrigues_axis_angle(R_B_ij)

            if theta_g < 1e-4 or theta_c < 1e-4:
                continue

            # Tsai uses modified Rodrigues: P = 2*sin(theta/2) * axis
            Pg = (2.0 * np.sin(theta_g / 2.0) * Pg_axis).reshape(3, 1)
            Pc = (2.0 * np.sin(theta_c / 2.0) * Pc_axis).reshape(3, 1)
            A_row = CalibrationMath.skew((Pg + Pc).ravel())
            b_row = (Pc - Pg).ravel()  # Tsai: skew(Pg+Pc) @ Pcg = Pc - Pg
            M.append(A_row)
            b.append(b_row)

        if len(M) < 2:
            raise ValueError(f"Not enough valid motion pairs ({len(M)}).")

        M = np.vstack(M)
        b = np.concatenate(b)
        Pcg_prime, residuals, rank, sv = np.linalg.lstsq(M, b, rcond=None)

        Pcg_norm_sq = np.dot(Pcg_prime, Pcg_prime)
        Pcg_prime_norm = np.sqrt(Pcg_norm_sq)
        half_theta = np.arcsin(min(Pcg_prime_norm, 1.0))
        theta = 2.0 * half_theta

        if Pcg_prime_norm > 1e-10:
            Pcg_unit = Pcg_prime / Pcg_prime_norm
        else:
            Pcg_unit = np.array([0., 0., 1.])

        rvec_X = (Pcg_unit * theta).reshape(3, 1)
        R_X, _ = cv2.Rodrigues(rvec_X)

        M_t, b_t = [], []
        for i in range(N):
            R_A_i = np.asarray(R_gripper2base[i], dtype=np.float64).reshape(3, 3)
            t_A_i = np.asarray(t_gripper2base[i], dtype=np.float64).ravel()[:3]
            t_B_i = np.asarray(t_target2cam[i], dtype=np.float64).ravel()[:3]

            A_t_row = R_A_i - np.eye(3)
            b_t_row = R_X @ t_B_i - t_A_i
            M_t.append(A_t_row)
            b_t.append(b_t_row)

        M_t = np.vstack(M_t)
        b_t = np.concatenate(b_t)
        t_X, residuals_t, rank_t, sv_t = np.linalg.lstsq(M_t, b_t, rcond=None)

        return R_X, t_X.ravel()

    @staticmethod
    def compute_reprojection_error(R_gripper2base, t_gripper2base,
                                   R_target2cam, t_target2cam,
                                   R_end2cam, t_end2cam):
        X = CalibrationMath.homogeneous_matrix(R_end2cam, t_end2cam)
        errors = []
        for i in range(len(R_gripper2base)):
            A = CalibrationMath.homogeneous_matrix(R_gripper2base[i], t_gripper2base[i])
            B = CalibrationMath.homogeneous_matrix(R_target2cam[i], t_target2cam[i])
            error = np.linalg.norm(A @ X - X @ B, 'fro')
            errors.append(error)
        return np.mean(errors), errors


cm = CalibrationMath()

print("=" * 60)
print("Test 1: Euler to Rotation Matrix (sXYZ convention)")
print("=" * 60)

# RotX(90)
R = cm.euler_to_rotation_matrix(90, 0, 0)
print("RotX(90):\n", np.round(R, 3))
assert np.allclose(R[:, 0], [1, 0, 0], atol=1e-6)
assert np.allclose(R[:, 1], [0, 0, 1], atol=1e-6)
assert np.allclose(R[:, 2], [0, -1, 0], atol=1e-6)
print("[PASS] RotX(90) correct\n")

# RotZ(90)
R2 = cm.euler_to_rotation_matrix(0, 0, 90)
print("RotZ(90):\n", np.round(R2, 3))
assert np.allclose(R2[:, 0], [0, 1, 0], atol=1e-6)
assert np.allclose(R2[:, 1], [-1, 0, 0], atol=1e-6)
assert np.allclose(R2[:, 2], [0, 0, 1], atol=1e-6)
print("[PASS]RotZ(90) correct\n")

# Identity
R3 = cm.euler_to_rotation_matrix(0, 0, 0)
assert np.allclose(R3, np.eye(3), atol=1e-10)
print("[PASS]Euler(0,0,0) = I\n")

print("=" * 60)
print("Test 2: Homogeneous Matrix & Transform")
print("=" * 60)

T = cm.homogeneous_matrix(np.eye(3), [100, 200, 300])
assert T.shape == (4, 4) and T[3, 3] == 1.0
assert np.allclose(T[:3, 3], [100, 200, 300])
p_t = cm.transform_point(T, np.array([50, 0, 0]))
assert np.allclose(p_t, [150, 200, 300])
print("[PASS]Homogeneous transform correct\n")

print("=" * 60)
print("Test 3: Tsai-Lenz Hand-Eye Calibration (Synthetic)")
print("=" * 60)

R_X_true = cm.euler_to_rotation_matrix(10, -5, 15)
t_X_true = np.array([50.0, -30.0, 100.0])
X_true = cm.homogeneous_matrix(R_X_true, t_X_true)
print(f"Ground truth t_end2cam: {t_X_true}")

np.random.seed(42)
N = 15
R_g2b, t_g2b, R_t2c, t_t2c = [], [], [], []

for i in range(N):
    rx = np.random.uniform(-40, 40)
    ry = np.random.uniform(-40, 40)
    rz = np.random.uniform(-40, 40)
    tx = np.random.uniform(-300, 300)
    ty = np.random.uniform(-300, 300)
    tz = np.random.uniform(100, 600)
    R_A = cm.euler_to_rotation_matrix(rx, ry, rz)
    t_A = np.array([tx, ty, tz])
    A = cm.homogeneous_matrix(R_A, t_A)

    # A_i @ X = X @ B_i  =>  B_i = X^{-1} @ A_i @ X
    B = np.linalg.inv(X_true) @ A @ X_true

    R_g2b.append(R_A)
    t_g2b.append(t_A)
    R_t2c.append(B[:3, :3])
    t_t2c.append(B[:3, 3])

R_X_est, t_X_est = cm.tsai_hand_eye_calibration(R_g2b, t_g2b, R_t2c, t_t2c)

print(f"R error: {np.linalg.norm(R_X_est - R_X_true):.8f}")
print(f"t error: {np.linalg.norm(t_X_est - t_X_true):.6f} mm")

R_err = np.linalg.norm(R_X_est - R_X_true)
t_err = np.linalg.norm(t_X_est - t_X_true)
assert R_err < 0.05, f"Rotation error too large: {R_err}"
assert t_err < 2.0, f"Translation error too large: {t_err:.2f}"
print("[PASS]Tsai-Lenz calibration PASSED\n")

mean_err, _ = cm.compute_reprojection_error(R_g2b, t_g2b, R_t2c, t_t2c, R_X_est, t_X_est)
print(f"Mean reprojection error: {mean_err:.8f}")
assert mean_err < 5.0, f"Reprojection error too large: {mean_err:.4f}"
print("[PASS]Reprojection error acceptable\n")

print("=" * 60)
print("Test 4: Full Pipeline P_base = T_base_end @ T_end_cam @ P_cam")
print("=" * 60)

P_cam = np.array([100.0, -50.0, 500.0])
R_base_end = cm.euler_to_rotation_matrix(30, -15, 45)
t_base_end = np.array([300.0, 200.0, 400.0])
T_base_end = cm.homogeneous_matrix(R_base_end, t_base_end)

P_base = cm.transform_point(T_base_end @ X_true, P_cam)
print(f"P_cam  = {P_cam}")
print(f"P_base = {np.round(P_base, 3)}")

# Verify step-by-step
P_end = cm.transform_point(X_true, P_cam)
P_base_check = cm.transform_point(T_base_end, P_end)
assert np.allclose(P_base, P_base_check, atol=1e-6)
print("[PASS]Full pipeline transformation correct\n")

print("=" * 60)
print("ALL TESTS PASSED!")
print("=" * 60)

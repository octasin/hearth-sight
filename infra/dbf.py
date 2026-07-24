from functools import lru_cache
import UnityPy
from UnityPy import config as unitypy_config
from src.infra.base import InfraModule
from src.infra.paths import paths


class DbfModule(InfraModule):
    @lru_cache(maxsize=1)
    def _env(self):
        path_result = self._bubble(paths.game(), paths)
        if self.is_error(path_result):
            return path_result
        dbf_path = path_result / "Data" / "Win" / "dbf.unity3d"
        unitypy_config.FALLBACK_UNITY_VERSION = "6000.3.1111"
        try:
            return UnityPy.load(str(dbf_path))
        except Exception:
            return self._err(f"failed to load dbf.unity3d: {dbf_path}")

    def _read_container(self, name: str):
        env = self._env()
        if self.is_error(env):
            return env
        asset_path = f"Assets/Game/DBF-Asset/{name}.asset"
        if asset_path not in env.container:
            return self._err(f"{name}.asset not found in dbf.unity3d")
        return env.container[asset_path].read_typetree()

    @lru_cache(maxsize=8)
    def read_records(self, name: str):
        data = self._read_container(name)
        if self.is_error(data):
            return data
        if "Records" not in data:
            return self._err(f"{name}.asset missing Records field")
        return data["Records"]

    @lru_cache
    def read_event_map(self):
        data = self._read_container("EventMap")
        if self.is_error(data):
            return data
        if "m_Values" not in data or "m_Keys" not in data:
            return self._err("EventMap.asset missing m_Values or m_Keys field")
        return dict(zip(data["m_Values"], data["m_Keys"]))


dbf = DbfModule()

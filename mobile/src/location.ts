import * as Device from "expo-device";
import * as Location from "expo-location";
import { CapturedFix, captureVisitFix } from "./visit";

/** One GPS fix from the phone, for a check-in or for cash (R06-BR1, R09-BR3). It never stops the action. */
export async function readFixFromDevice(): Promise<CapturedFix> {
  return captureVisitFix({
    requestForegroundPermissionsAsync: () => Location.requestForegroundPermissionsAsync(),
    getCurrentPositionAsync: () => Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.High }),
    getLastKnownPositionAsync: (maxAge) => Location.getLastKnownPositionAsync({ maxAge }),
    getUptimeMs: async () => {
      try {
        return await Device.getUptimeAsync();
      } catch {
        return typeof performance !== "undefined" ? Math.round(performance.now()) : 0;
      }
    },
  });
}

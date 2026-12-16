import React, { useMemo } from "react";
import { PixelRatio, StyleSheet, View } from "react-native";
import qrcode from "qrcode-generator";

// Whole screen pixels, so no light line shows between the cells.
const CELL = PixelRatio.roundToNearestPixel(5);
const QUIET = 4 * CELL; // the empty border that a scanner needs

/** A QR code from plain Views: no native module and no image. Always black on white, for the scanner. */
export function QrCode({ value, label }: { value: string; label: string }) {
  const rows = useMemo(() => {
    const qr = qrcode(0, "M");
    qr.addData(value);
    qr.make();
    const size = qr.getModuleCount();
    // Join the cells of one color into one View: about 10 times fewer Views.
    return Array.from({ length: size }, (_, row) => {
      const runs: { dark: boolean; length: number }[] = [];
      for (let col = 0; col < size; col += 1) {
        const dark = qr.isDark(row, col);
        const last = runs[runs.length - 1];
        if (last && last.dark === dark) last.length += 1;
        else runs.push({ dark, length: 1 });
      }
      return runs;
    });
  }, [value]);

  return (
    <View style={styles.box} accessible accessibilityRole="image" accessibilityLabel={label}>
      {rows.map((runs, row) => (
        <View key={row} style={styles.row}>
          {runs.map((run, i) => (
            <View key={i} style={{ width: run.length * CELL, height: CELL, backgroundColor: run.dark ? "#000000" : "#ffffff" }} />
          ))}
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  box: { alignSelf: "center", padding: QUIET, backgroundColor: "#ffffff" },
  row: { flexDirection: "row" },
});

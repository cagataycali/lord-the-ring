package com.huahen.btutil.utils;

import defpackage.d6g;
import java.util.Arrays;

/* JADX INFO: loaded from: classes4.dex */
public class BleVendorDataParser {
    private static final int AD_TYPE_VENDOR = 255;
    private static final int CID_TARGET = 8939;
    private static final int LEN_BID = 2;
    private static final int LEN_CID = 2;
    private static final int LEN_MAC = 6;
    private static final int LEN_PID = 2;
    private static final int LEN_RESERVE = 16;
    private static final int LEN_STATE = 1;
    private static final int MIN_VENDOR_DATA_LEN = 29;
    private static final int OFFSET_BID = 2;
    private static final int OFFSET_CID = 0;
    private static final int OFFSET_MAC = 7;
    private static final int OFFSET_PID = 4;
    private static final int OFFSET_RESERVE = 13;
    private static final int OFFSET_STATE = 6;
    private static final String TAG = "BleVendorDataParser";
    private static final byte XOR_KEY = -83;

    public static class VendorData {
        private int bid;
        private int bluetoothState;
        private int cid;
        private boolean isValid;
        private String macAddress;
        private int pid;
        private byte[] reserveBytes;

        public int getBid() {
            return this.bid;
        }

        public int getBluetoothState() {
            return this.bluetoothState;
        }

        public int getCid() {
            return this.cid;
        }

        public String getMacAddress() {
            return this.macAddress;
        }

        public int getPid() {
            return this.pid;
        }

        public byte[] getReserveBytes() {
            return this.reserveBytes;
        }

        public boolean isValid() {
            return this.isValid;
        }

        public void setBid(int i) {
            this.bid = i;
        }

        public void setBluetoothState(int i) {
            this.bluetoothState = i;
        }

        public void setCid(int i) {
            this.cid = i;
        }

        public void setMacAddress(String str) {
            this.macAddress = str;
        }

        public void setPid(int i) {
            this.pid = i;
        }

        public void setReserveBytes(byte[] bArr) {
            this.reserveBytes = bArr;
        }

        public void setValid(boolean z) {
            this.isValid = z;
        }

        public String toString() {
            StringBuilder sb = new StringBuilder();
            sb.append("VendorData{cid=0x");
            sb.append(Integer.toHexString(this.cid));
            sb.append(", bid=0x");
            sb.append(Integer.toHexString(this.bid));
            sb.append(", pid=0x");
            sb.append(Integer.toHexString(this.pid));
            sb.append(", bluetoothState=");
            sb.append(this.bluetoothState == 0 ? "未连接" : "已连接");
            sb.append(", macAddress='");
            sb.append(this.macAddress);
            sb.append('\'');
            sb.append(", reserveBytes=");
            sb.append(Arrays.toString(this.reserveBytes));
            sb.append(", isValid=");
            sb.append(this.isValid);
            sb.append('}');
            return sb.toString();
        }
    }

    private static int bytesToShort(byte[] bArr, int i, int i2) {
        if (i2 != 2 || i2 + i > bArr.length) {
            return 0;
        }
        return (bArr[i] & 255) | ((bArr[i + 1] & 255) << 8);
    }

    private static String decryptMac(byte[] bArr) {
        if (bArr == null || bArr.length != 6) {
            return "无效MAC";
        }
        byte[] bArr2 = new byte[6];
        for (int i = 0; i < 6; i++) {
            bArr2[i] = (byte) (bArr[i] ^ XOR_KEY);
        }
        StringBuilder sb = new StringBuilder();
        for (int i2 = 0; i2 < 6; i2++) {
            sb.append(String.format("%02X", Byte.valueOf(bArr2[i2])));
            if (i2 < 5) {
                sb.append(d6g.c);
            }
        }
        return sb.toString();
    }

    private static byte[] extractVendorData(byte[] bArr) {
        int i = 0;
        while (i < bArr.length) {
            int i2 = i + 1;
            int i3 = bArr[i] & 255;
            if (i3 == 0) {
                return null;
            }
            int i4 = i + 2;
            int i5 = bArr[i2] & 255;
            int i6 = i3 - 1;
            int i7 = i4 + i6;
            if (i7 > bArr.length) {
                return null;
            }
            if (i5 == 255) {
                byte[] bArr2 = new byte[i6];
                System.arraycopy(bArr, i4, bArr2, 0, i6);
                return bArr2;
            }
            i = i7;
        }
        return null;
    }

    public static boolean isBluetoothConnected(VendorData vendorData) {
        return vendorData.isValid() && vendorData.getBluetoothState() == 1;
    }

    public static boolean isTargetProduct(VendorData vendorData, int i) {
        return vendorData.isValid() && vendorData.getPid() == i;
    }

    public static VendorData parseVendorData(byte[] bArr) {
        byte[] bArrExtractVendorData;
        VendorData vendorData = new VendorData();
        vendorData.setValid(false);
        if (bArr != null && bArr.length != 0 && (bArrExtractVendorData = extractVendorData(bArr)) != null && bArrExtractVendorData.length >= 29) {
            try {
                int iBytesToShort = bytesToShort(bArrExtractVendorData, 0, 2);
                vendorData.setCid(iBytesToShort);
                if (iBytesToShort != CID_TARGET) {
                    Integer.toHexString(iBytesToShort);
                    Integer.toHexString(CID_TARGET);
                    return vendorData;
                }
                vendorData.setBid(bytesToShort(bArrExtractVendorData, 2, 2));
                vendorData.setPid(bytesToShort(bArrExtractVendorData, 4, 2));
                int i = bArrExtractVendorData[6] & 255;
                if (i < 0 || i > 1) {
                    Integer.toHexString(i);
                }
                vendorData.setBluetoothState(i);
                vendorData.setMacAddress(decryptMac(Arrays.copyOfRange(bArrExtractVendorData, 7, 13)));
                vendorData.setReserveBytes(Arrays.copyOfRange(bArrExtractVendorData, 13, 29));
                vendorData.setValid(true);
                vendorData.toString();
            } catch (Exception unused) {
                vendorData.setValid(false);
            }
        }
        return vendorData;
    }
}

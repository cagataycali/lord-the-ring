package defpackage;

import android.util.Log;
import com.watchfun.bleManager.utils.BleCommonUtils;
import com.watchfun.health.utils.DateUtils;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Calendar;
import java.util.Date;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TimeZone;

/* JADX INFO: loaded from: classes5.dex */
public class hy7 extends tz6 {
    public static final String m = "BLEProtocolManager";
    public static final int n = 40;
    public static final long o = 1000;
    public static final String p = "56FF";
    public static final String q = "33F3";
    public static final String r = "33F4";
    public static final short s = -770;
    public static final int t = 5;
    public long g;
    public int h;
    public long i;
    public int j;
    public long k;
    public long l;

    public static class a {
        public static final int A = 27;
        public static final int B = 28;
        public static final int C = 29;
        public static final int D = 30;
        public static final int E = 31;
        public static final int F = 32;
        public static final int G = 33;
        public static final int H = 34;
        public static final int I = 35;
        public static final int J = 36;
        public static final int K = 37;
        public static final int L = 38;
        public static final int M = 39;
        public static final int N = 40;
        public static final int O = 41;
        public static final int P = 42;
        public static final int Q = 43;
        public static final int R = 45;
        public static final int S = 47;
        public static final int T = 48;
        public static final int U = 49;
        public static final int V = 50;
        public static final int W = 51;
        public static final int X = 52;
        public static final int Y = 53;
        public static final int Z = 54;
        public static final int a = 1;
        public static final int a0 = 55;
        public static final int b = 2;
        public static final int b0 = 61;
        public static final int c = 3;
        public static final int c0 = 62;
        public static final int d = 4;
        public static final int d0 = 63;
        public static final int e = 5;
        public static final int e0 = 64;
        public static final int f = 6;
        public static final int f0 = 65;
        public static final int g = 7;
        public static final int g0 = 66;
        public static final int h = 8;
        public static final int h0 = 67;
        public static final int i = 9;
        public static final int i0 = 69;
        public static final int j = 10;
        public static final int k = 11;
        public static final int l = 12;
        public static final int m = 13;
        public static final int n = 14;
        public static final int o = 15;
        public static final int p = 16;
        public static final int q = 17;
        public static final int r = 18;
        public static final int s = 19;
        public static final int t = 20;
        public static final int u = 21;
        public static final int v = 22;
        public static final int w = 23;
        public static final int x = 24;
        public static final int y = 25;
        public static final int z = 26;
    }

    private byte[] buildTimestamp(long j) {
        byte[] bArr = new byte[6];
        for (int i = 0; i < 6; i++) {
            bArr[i] = (byte) ((j >> (i * 8)) & 255);
        }
        return bArr;
    }

    private String formatMacAddress(byte[] bArr) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < bArr.length; i++) {
            if (i > 0) {
                sb.append(d6g.c);
            }
            sb.append(String.format(Locale.US, "%02X", Integer.valueOf(bArr[i] & 255)));
        }
        return sb.toString();
    }

    public static long localTimeToUtcTimestamp(Calendar calendar) {
        long timeInMillis = calendar.getTimeInMillis();
        return (timeInMillis + ((long) calendar.getTimeZone().getOffset(timeInMillis))) / 1000;
    }

    private List<kz0> parseAlarmList(ByteBuffer byteBuffer) {
        ArrayList arrayList = new ArrayList();
        while (byteBuffer.remaining() >= 4) {
            int i = byteBuffer.get() & 255;
            int i2 = byteBuffer.get() & 255;
            int i3 = byteBuffer.get() & 255;
            byte b = byteBuffer.get();
            int i4 = b & 255;
            if (i != 0 || i2 != 0 || i3 != 0 || i4 != 0) {
                int i5 = b & 127;
                if (i2 <= 23 && i3 <= 59) {
                    arrayList.add(new kz0(i == 1, i2, i3, i5));
                }
            }
        }
        return arrayList;
    }

    private void parseAudioPacketData(int i, int i2, int i3, byte[] bArr, ByteBuffer byteBuffer, Map<String, Object> map) {
        map.put("raw_payload", bArr);
        map.put("packet_data_length", Integer.valueOf(bArr != null ? bArr.length : 0));
        if (byteBuffer.remaining() < 6) {
            map.put("timestamp", 0L);
            map.put("frame_count", 0);
            map.put("opus_frames", new ArrayList());
            return;
        }
        map.put("timestamp", Long.valueOf(readTimestamp(byteBuffer)));
        map.put("opus_frame_size", 40);
        if (byteBuffer.remaining() <= 0) {
            map.put("frame_count", 0);
            map.put("opus_frames", new ArrayList());
            return;
        }
        int iRemaining = byteBuffer.remaining();
        map.put("opus_payload_length", Integer.valueOf(iRemaining));
        int i4 = iRemaining / 40;
        int i5 = iRemaining % 40;
        if (i5 != 0) {
            Log.w(m, "Audio payload length is not aligned to opus frame size, payloadLength=" + iRemaining + ", remainder=" + i5);
        }
        map.put("frame_count", Integer.valueOf(i4));
        ArrayList arrayList = new ArrayList();
        for (int i6 = 0; i6 < i4 && byteBuffer.remaining() >= 40; i6++) {
            byte[] bArr2 = new byte[40];
            byteBuffer.get(bArr2);
            arrayList.add(bArr2);
        }
        map.put("opus_frames", arrayList);
        if (i != 52 || i2 <= 0) {
            return;
        }
        long jCurrentTimeMillis = System.currentTimeMillis();
        if (i3 == 1) {
            this.g = jCurrentTimeMillis;
            this.h = 0;
            this.i = 0L;
            this.j = i2;
            this.k = jCurrentTimeMillis;
            this.l = 0L;
        }
        this.h++;
        this.i += (long) iRemaining;
        long jCurrentTimeMillis2 = System.currentTimeMillis();
        long j = this.k;
        if (jCurrentTimeMillis2 - j >= 1000) {
            long j2 = this.i - this.l;
            double d = (jCurrentTimeMillis2 - j) / 1000.0d;
            if (d <= 0.0d) {
                d = 0.001d;
            }
            zk8.e(m, String.format(Locale.US, "离线音频同步速率(约1s) | BLE包进度 %d/%d | 本窗口Opus字节 %d | 窗口时长 %.3fs | 速率 %.2f KB/s | 累计Opus字节 %d", Integer.valueOf(i3), Integer.valueOf(i2), Long.valueOf(j2), Double.valueOf(d), Double.valueOf((j2 / 1024.0d) / d), Long.valueOf(this.i)));
            this.k = jCurrentTimeMillis2;
            this.l = this.i;
        }
        if (i3 == i2) {
            long jCurrentTimeMillis3 = System.currentTimeMillis();
            double d2 = (jCurrentTimeMillis3 - this.g) / 1000.0d;
            double d3 = d2 <= 0.0d ? 0.001d : d2;
            double d4 = (this.i / 1024.0d) / d3;
            SimpleDateFormat simpleDateFormat = new SimpleDateFormat("yyyy-MM-dd HH:mm:ss.SSS", Locale.getDefault());
            zk8.d(m, String.format(Locale.US, "离线音频同步统计 | 总包数(BLE分包): %d/%d | Opus负载字节(文件大小): %d | 40B帧数: %d  | 传输开始: %s | 传输结束: %s | 时长: %.3fs | 平均速率: %.2f KB/s", Integer.valueOf(this.h), Integer.valueOf(this.j), Long.valueOf(this.i), Long.valueOf(this.i / 40), simpleDateFormat.format(new Date(this.g)), simpleDateFormat.format(new Date(jCurrentTimeMillis3)), Double.valueOf(d3), Double.valueOf(d4)));
        }
    }

    /*  JADX ERROR: Type inference failed
        jadx.core.utils.exceptions.JadxOverflowException: Type inference error: updates count limit reached with updateSeq = 19501. Try increasing type updates limit count.
        	at jadx.core.utils.ErrorsCounter.addError(ErrorsCounter.java:59)
        	at jadx.core.utils.ErrorsCounter.error(ErrorsCounter.java:31)
        	at jadx.core.dex.attributes.nodes.NotificationAttrNode.addError(NotificationAttrNode.java:19)
        	at jadx.core.dex.visitors.typeinference.TypeInferenceVisitor.visit(TypeInferenceVisitor.java:79)
        */
    private void parseCommandData(int r26, byte[] r27, int r28, int r29) {
        /*
            Method dump skipped, instruction units count: 1950
            To view this dump add '--comments-level debug' option
        */
        throw new UnsupportedOperationException("Method not decompiled: defpackage.hy7.parseCommandData(int, byte[], int, int):void");
    }

    private long readTimestamp(ByteBuffer byteBuffer) {
        long j = 0;
        for (int i = 0; i < 6; i++) {
            j |= ((long) (byteBuffer.get() & 255)) << (i * 8);
        }
        return BleCommonUtils.deviceTimestampToUtcTimestamp(j);
    }

    public static Calendar utcTimestampToLocalTime(long j, TimeZone timeZone) {
        Calendar calendar = Calendar.getInstance(timeZone);
        calendar.setTimeInMillis(j * 1000);
        return calendar;
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] buildPacket(int i, int i2, int i3, byte[] bArr) {
        ByteBuffer byteBufferAllocate = ByteBuffer.allocate((bArr != null ? bArr.length : 0) + 10);
        byteBufferAllocate.order(ByteOrder.LITTLE_ENDIAN);
        byteBufferAllocate.putShort((short) -770);
        byteBufferAllocate.putShort((short) i);
        byteBufferAllocate.putShort((short) i2);
        byteBufferAllocate.putShort((short) i3);
        byteBufferAllocate.putShort((short) (bArr != null ? bArr.length : 0));
        if (bArr != null && bArr.length > 0) {
            byteBufferAllocate.put(bArr);
        }
        return byteBufferAllocate.array();
    }

    public byte[] clearOfflineAudioData() {
        return clearOfflineAudioData(0);
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] closeHeartRate() {
        return buildPacket(8, 1, 1, null);
    }

    public byte[] controlAudioMode(int i) {
        return buildPacket(48, 1, 1, new byte[]{(byte) i, 0});
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] controlMultiSport(int i) {
        return buildPacket(38, 1, 1, new byte[]{(byte) i});
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] deviceOperation(int i) {
        return buildPacket(39, 1, 1, new byte[]{(byte) i});
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] getBattery() {
        return buildPacket(6, 1, 1, new byte[]{0, 0});
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] getDeviceInfo() {
        return buildPacket(37, 1, 1, new byte[0]);
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] getHealthRecord(int i) {
        return buildPacket(36, 1, 1, new byte[]{(byte) i});
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] getMTU() {
        return buildPacket(3, 1, 1, new byte[]{0, 0});
    }

    public byte[] getOfflineAudioData() {
        return buildPacket(52, 1, 1, new byte[0]);
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] getSleepData(int i) {
        return buildPacket(34, 1, 1, new byte[]{(byte) i});
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] getSportStatus() {
        return buildPacket(9, 1, 1, new byte[]{0, 0});
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] getStepCountInfo(int i) {
        return buildPacket(33, 1, 1, new byte[]{(byte) i});
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] getStepInfo() {
        return buildPacket(29, 1, 1, null);
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] openCloseBpBsHrv(int i, int i2) {
        return buildPacket(15, 1, 1, new byte[]{(byte) i, (byte) i2});
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] openCloseSpo2(boolean z) {
        return buildPacket(23, 1, 1, new byte[]{z ? (byte) 1 : (byte) 0});
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] openCloseTemperature(boolean z) {
        return buildPacket(20, 1, 1, new byte[]{z ? (byte) 1 : (byte) 0});
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] openHeartRate() {
        return buildPacket(7, 1, 1, null);
    }

    @Override // defpackage.tz6, defpackage.qz6
    public void parseReceivedData(byte[] bArr) {
        if (bArr == null || bArr.length < 10) {
            StringBuilder sb = new StringBuilder();
            sb.append("JY RING Invalid data length ,hex:");
            if (bArr == null) {
                bArr = new byte[0];
            }
            sb.append(BleCommonUtils.bytesToHex(bArr));
            zk8.e(m, sb.toString());
            return;
        }
        ByteBuffer byteBufferWrap = ByteBuffer.wrap(bArr);
        byteBufferWrap.order(ByteOrder.LITTLE_ENDIAN);
        short s2 = byteBufferWrap.getShort();
        if (s2 != -770) {
            zk8.e(m, "JY RING Invalid header: " + String.format("0x%04X", Short.valueOf(s2)));
            return;
        }
        int i = byteBufferWrap.getShort() & cwf.d;
        int i2 = byteBufferWrap.getShort() & cwf.d;
        int i3 = byteBufferWrap.getShort() & cwf.d;
        int i4 = 65535 & byteBufferWrap.getShort();
        if (bArr.length != i4 + 10) {
            zk8.e(m, "JY RING Data length mismatch");
            return;
        }
        byte[] bArr2 = new byte[i4];
        byteBufferWrap.get(bArr2);
        if (i == 34) {
            StringBuilder sb2 = new StringBuilder();
            sb2.append("====睡眠数据====设备响应有数据,16进制值:");
            sb2.append(BleCommonUtils.bytesToHex(bArr));
        } else if (i == 43) {
            zk8.d("JYRingDevice", "====睡眠数据====设备响应睡眠睡觉为空,16进制值:" + BleCommonUtils.bytesToHex(bArr));
        } else if (i == 36) {
            StringBuilder sb3 = new StringBuilder();
            sb3.append("====健康记录====设备响应有数据,16进制值:");
            sb3.append(BleCommonUtils.bytesToHex(bArr));
        } else if (i == 45) {
            zk8.d("JYRingDevice", "====健康记录====设备响应为空,16进制值:" + BleCommonUtils.bytesToHex(bArr));
        } else if (i == 52) {
            zk8.d(m, "收到离线音频0x34, totalPackets=" + i2 + ", currentPacket=" + i3 + ", dataLength=" + i4);
        } else if (i != 50 && i != 51 && i != 52) {
            zk8.d("JYRingDevice", "====蓝牙指令====收到设备指令,16进制值:" + BleCommonUtils.bytesToHex(bArr));
        }
        parseCommandData(i, bArr2, i2, i3);
    }

    public byte[] pauseOrResumeAudio(int i) {
        return buildPacket(49, 1, 1, new byte[]{(byte) i, 0});
    }

    public byte[] pauseOrResumeSport(int i) {
        return buildPacket(10, 1, 1, new byte[]{(byte) i, 0});
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] pauseSport() {
        return buildPacket(10, 1, 1, new byte[]{0, 0});
    }

    public byte[] queryAlarmList() {
        return buildPacket(69, 1, 1, null);
    }

    public byte[] queryAudioState() {
        return buildPacket(47, 1, 1, new byte[]{0, 0});
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] queryDeviceFeature() {
        return buildPacket(55, 1, 1, new byte[]{0, 0});
    }

    public byte[] queryOfflineAudioFileCount() {
        return buildPacket(61, 1, 1, new byte[0]);
    }

    public byte[] requestDeviceUnbind() {
        return buildPacket(67, 1, 1, null);
    }

    public byte[] sendAppHeartbeat() {
        return buildPacket(62, 1, 1, null);
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] sendPaste() {
        return buildPacket(41, 1, 1, new byte[]{1});
    }

    public byte[] setAlarmList(List<kz0> list) {
        ByteBuffer byteBufferAllocate = ByteBuffer.allocate(20);
        byteBufferAllocate.order(ByteOrder.LITTLE_ENDIAN);
        int i = 0;
        while (i < 5) {
            kz0 kz0Var = (list == null || i >= list.size()) ? null : list.get(i);
            if (kz0Var == null) {
                byteBufferAllocate.putInt(0);
            } else {
                byteBufferAllocate.put(kz0Var.isEnabled() ? (byte) 1 : (byte) 0);
                byteBufferAllocate.put((byte) (kz0Var.getHour() & 255));
                byteBufferAllocate.put((byte) (kz0Var.getMinute() & 255));
                byteBufferAllocate.put((byte) (kz0Var.getRepeatMask() & 127));
            }
            i++;
        }
        return buildPacket(65, 1, 1, byteBufferAllocate.array());
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] setAppInfo(byte[] bArr) {
        ByteBuffer byteBufferAllocate = ByteBuffer.allocate(13);
        byteBufferAllocate.order(ByteOrder.LITTLE_ENDIAN);
        byteBufferAllocate.put((byte) 0);
        byteBufferAllocate.put(bArr);
        return buildPacket(26, 1, 1, byteBufferAllocate.array());
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] setAppRunningInfo(int i) {
        ByteBuffer byteBufferAllocate = ByteBuffer.allocate(4);
        byteBufferAllocate.order(ByteOrder.LITTLE_ENDIAN);
        byteBufferAllocate.putInt(i);
        return buildPacket(28, 1, 1, byteBufferAllocate.array());
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] setAutoHeartRateSetting(int i, int i2, int i3, int i4, boolean z, int i5) {
        ByteBuffer byteBufferAllocate = ByteBuffer.allocate(6);
        byteBufferAllocate.order(ByteOrder.LITTLE_ENDIAN);
        byteBufferAllocate.put((byte) i);
        byteBufferAllocate.put((byte) i2);
        byteBufferAllocate.put((byte) i3);
        byteBufferAllocate.put((byte) i4);
        byteBufferAllocate.put(z ? (byte) 1 : (byte) 0);
        byteBufferAllocate.put((byte) i5);
        return buildPacket(30, 1, 1, byteBufferAllocate.array());
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] setAuxFunction(int i, int i2, int i3, int i4, int i5, int i6, int i7, int i8, int i9, int i10, int i11) {
        ByteBuffer byteBufferAllocate = ByteBuffer.allocate(13);
        byteBufferAllocate.order(ByteOrder.LITTLE_ENDIAN);
        byteBufferAllocate.put((byte) i);
        byteBufferAllocate.put((byte) i2);
        byteBufferAllocate.put((byte) 0);
        byteBufferAllocate.put((byte) 0);
        byteBufferAllocate.put((byte) i3);
        byteBufferAllocate.put((byte) i4);
        byteBufferAllocate.put((byte) i5);
        byteBufferAllocate.put((byte) i6);
        byteBufferAllocate.put((byte) i7);
        byteBufferAllocate.put((byte) i8);
        byteBufferAllocate.put((byte) i9);
        byteBufferAllocate.put((byte) i10);
        byteBufferAllocate.put((byte) i11);
        return buildPacket(13, 1, 1, byteBufferAllocate.array());
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] setBpCalibration(int i, int i2) {
        ByteBuffer byteBufferAllocate = ByteBuffer.allocate(4);
        byteBufferAllocate.order(ByteOrder.LITTLE_ENDIAN);
        byteBufferAllocate.putShort((short) i);
        byteBufferAllocate.putShort((short) i2);
        return buildPacket(19, 1, 1, byteBufferAllocate.array());
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] setSportTarget(int i) {
        ByteBuffer byteBufferAllocate = ByteBuffer.allocate(4);
        byteBufferAllocate.order(ByteOrder.LITTLE_ENDIAN);
        byteBufferAllocate.putInt(i);
        return buildPacket(12, 1, 1, byteBufferAllocate.array());
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] setTime(long j) {
        String str = new SimpleDateFormat(DateUtils.DATE_FORMAT_DATETIME_String_detail, Locale.getDefault()).format(new Date(Calendar.getInstance().getTimeInMillis()));
        StringBuilder sb = new StringBuilder();
        sb.append("setTime timestamp:");
        sb.append(j);
        sb.append(",格式化时间:");
        sb.append(str);
        ByteBuffer byteBufferAllocate = ByteBuffer.allocate(7);
        byteBufferAllocate.order(ByteOrder.LITTLE_ENDIAN);
        byteBufferAllocate.put(buildTimestamp(j));
        byteBufferAllocate.put((byte) 0);
        return buildPacket(1, 1, 1, byteBufferAllocate.array());
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] setTimeFormat(boolean z) {
        return buildPacket(14, 1, 1, new byte[]{(byte) (!z ? 1 : 0)});
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] setUserInfo(int i, int i2, int i3, int i4, int i5, long j) {
        ByteBuffer byteBufferAllocate = ByteBuffer.allocate(13);
        byteBufferAllocate.order(ByteOrder.LITTLE_ENDIAN);
        byteBufferAllocate.put((byte) i);
        byteBufferAllocate.put((byte) i2);
        byteBufferAllocate.put((byte) i3);
        byteBufferAllocate.put((byte) i4);
        byteBufferAllocate.put((byte) i5);
        for (int i6 = 0; i6 < 8; i6++) {
            byteBufferAllocate.put((byte) ((j >> (i6 * 8)) & 255));
        }
        return buildPacket(2, 1, 1, byteBufferAllocate.array());
    }

    public byte[] stopOfflineRecord() {
        return buildPacket(63, 1, 1, null);
    }

    public byte[] stopOfflineRecordTransfer() {
        return buildPacket(64, 1, 1, null);
    }

    @Override // defpackage.tz6, defpackage.qz6
    public byte[] vibrateLED(int i) {
        return buildPacket(4, 1, 1, new byte[]{(byte) i});
    }

    public byte[] clearOfflineAudioData(int i) {
        ByteBuffer byteBufferOrder = ByteBuffer.allocate(2).order(ByteOrder.LITTLE_ENDIAN);
        byteBufferOrder.putShort((short) i);
        zk8.d(m, "构建离线音频0x36清除回复, remainingFileCount=" + i);
        return buildPacket(54, 1, 1, byteBufferOrder.array());
    }
}

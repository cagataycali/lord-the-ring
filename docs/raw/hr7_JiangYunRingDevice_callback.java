    }

    @u4e({"SMAP\nJiangYunRingDevice.kt\nKotlin\n*S Kotlin\n*F\n+ 1 JiangYunRingDevice.kt\ncom/watchfun/bleManager/device/JiangYunRingDevice$healthDataCallback$1\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n*L\n1#1,1413:1\n1863#2,2:1414\n1863#2,2:1416\n1863#2,2:1418\n*S KotlinDebug\n*F\n+ 1 JiangYunRingDevice.kt\ncom/watchfun/bleManager/device/JiangYunRingDevice$healthDataCallback$1\n*L\n706#1:1414,2\n772#1:1416,2\n828#1:1418,2\n*E\n"})
    public static final class e implements tz6.a {
        public e() {
        }

        /* JADX INFO: Access modifiers changed from: private */
        public static final void onDataReceived$lambda$1$lambda$0(Map map, hr7 hr7Var) {
            Object obj = map.get("manufacturer_code");
            Object obj2 = map.get("product_model");
            Object obj3 = map.get("firmware_version");
            if (obj == null || obj2 == null) {
                return;
            }
            hr7Var.k = String.valueOf(Integer.parseInt(obj.toString(), 16));
            hr7Var.l = String.valueOf(Integer.parseInt(obj2.toString(), 16));
            hr7Var.m = String.valueOf(obj3);
            zk8.d("JYRingDevice", "获取设备信息成功:manufacturerCode:" + obj + " (16进制) -> " + hr7Var.k + " (10进制), productModel:" + obj2 + " (16进制) -> " + hr7Var.l + " (10进制) , firmwareVersion:" + obj3);
            ia6<String, String, eyf> vidPidListener = hr7Var.getVidPidListener();
            if (vidPidListener != null) {
                vidPidListener.invoke(hr7Var.k, hr7Var.l);
            }
        }

        /* JADX INFO: Access modifiers changed from: private */
        public static final void onDataReceived$lambda$18$lambda$17(hr7 hr7Var, y01 y01Var) {
            for (jpa jpaVar : hr7Var.B.values()) {
                if (jpaVar != null) {
                    jpaVar.onRealTimeSportData(y01Var);
                }
            }
        }

        /* JADX INFO: Access modifiers changed from: private */
        public static final void onDataReceived$lambda$2(hr7 hr7Var, int i) {
            for (jpa jpaVar : hr7Var.B.values()) {
                if (jpaVar != null) {
                    jpaVar.onMultiSportControlResult(i == 1, i);
                }
            }
        }

        /* JADX INFO: Access modifiers changed from: private */
        public static final void onDataReceived$lambda$20(int i, final hr7 hr7Var, int i2, int i3) {
            if (i == 16 || i == 48) {
                qra qraVar = hr7Var.A;
                if (qraVar != null) {
                    qraVar.onOfflineRecordingInProgress();
                    return;
                }
                return;
            }
            if (i != 80) {
                qra qraVar2 = hr7Var.A;
                if (qraVar2 != null) {
                    qraVar2.onAudioStateChanged(i2, i, i3);
                }
                qra qraVar3 = hr7Var.A;
                if (qraVar3 != null) {
                    qraVar3.onOfflineRecordingCompleted();
                    return;
                }
                return;
            }
            qra qraVar4 = hr7Var.A;
            if (qraVar4 != null) {
                qraVar4.onAudioStateChanged(i2, i, i3);
            }
            qra qraVar5 = hr7Var.A;
            if (qraVar5 != null) {
                qraVar5.onOfflineRecordingCompleted();
            }
            hr7Var.q.postDelayed(new Runnable() { // from class: kr7
                @Override // java.lang.Runnable
                public final void run() {
                    hr7.e.onDataReceived$lambda$20$lambda$19(hr7Var);
                }
            }, 300L);
        }

        /* JADX INFO: Access modifiers changed from: private */
        public static final void onDataReceived$lambda$20$lambda$19(hr7 hr7Var) {
            qra qraVar = hr7Var.A;
            if (qraVar != null) {
                qraVar.onOfflineRecordingInProgress();
            }
        }

        /* JADX INFO: Access modifiers changed from: private */
        public static final void onDataReceived$lambda$21(hr7 hr7Var, int i, int i2, int i3) {
            qra qraVar = hr7Var.A;
            if (qraVar != null) {
                qraVar.onAudioStateChanged(i, i2, i3);
            }
        }

        /* JADX INFO: Access modifiers changed from: private */
        public static final void onDataReceived$lambda$23$lambda$22(hr7 hr7Var, gv3 gv3Var) {
            qra qraVar = hr7Var.A;
            if (qraVar != null) {
                qraVar.onAudioPacketReceived(gv3Var);
            }
        }

        /* JADX INFO: Access modifiers changed from: private */
        public static final void onDataReceived$lambda$24(hr7 hr7Var) {
            qra qraVar = hr7Var.A;
            if (qraVar != null) {
                qraVar.onOfflineAudioEmpty();
            }
        }

        /* JADX INFO: Access modifiers changed from: private */
        public static final void onDataReceived$lambda$25(hr7 hr7Var, int i) {
            qra qraVar = hr7Var.A;
            if (qraVar != null) {
                qraVar.onOfflineAudioFileCount(i);
            }
        }

        /* JADX INFO: Access modifiers changed from: private */
        public static final void onDataReceived$lambda$26(hr7 hr7Var, int i) {
            qra qraVar = hr7Var.A;
            if (qraVar != null) {
                qraVar.onOfflineAudioUploadCompleted(i);
            }
            qra qraVar2 = hr7Var.A;
            if (qraVar2 != null) {
                qraVar2.onOfflineAudioCleared();
            }
        }

        /* JADX INFO: Access modifiers changed from: private */
        public static final void onDataReceived$lambda$3(hr7 hr7Var, int i, int i2) {
            for (jpa jpaVar : hr7Var.B.values()) {
                if (jpaVar != null) {
                    jpaVar.onPauseStateChanged(i, i2 == 1);
                }
            }
        }

        /* JADX INFO: Access modifiers changed from: private */
        public static final void onError$lambda$28$lambda$27(hr7 hr7Var, String str) {
            qra qraVar = hr7Var.A;
            if (qraVar != null) {
                qraVar.onAudioSyncError(str);
            }
        }

        @Override // tz6.a
        public void onDataReceived(final int i, final Map<String, Object> map, tz6.b bVar) {
            int i2;
            int i3;
            int i4;
            List list;
            Object obj;
            String str;
            hr7 hr7Var;
            boolean z;
            int i5;
            int i6;
            int i7;
            hr7 hr7Var2;
            List list2;
            String str2;
            String str3;
            boolean z2;
            int i8;
            int i9;
            int i10;
            e eVar;
            int i11;
            int i12;
            int i13;
            int i14;
            int i15;
            int i16;
            boolean z3;
            int i17;
            int i18;
            int i19;
            nj7.checkNotNullParameter(bVar, dq1.z);
            if (i == 6) {
                Object obj2 = map != null ? map.get("battery_percent") : null;
                Integer num = obj2 instanceof Integer ? (Integer) obj2 : null;
                if (num != null) {
                    int iCoerceIn = p8c.coerceIn(num.intValue(), 0, 100);
                    zk8.d("JYRingDevice", "获取电量成功 level:" + iCoerceIn);
                    t96<Integer, eyf> batteryListener = hr7.this.getBatteryListener();
                    if (batteryListener != null) {
                        batteryListener.invoke(Integer.valueOf(iCoerceIn));
                        eyf eyfVar = eyf.a;
                        return;
                    }
                    return;
                }
                return;
            }
            if (i == 7) {
                zk8.d("JYRingDevice", "打开心率回复回复>>");
                return;
            }
            if (i == 8) {
                zk8.d("JYRingDevice", "关闭心率回复>>");
                return;
            }
            if (i == 10) {
                Object obj3 = map != null ? map.get("current_sport_id") : null;
                Integer num2 = obj3 instanceof Integer ? (Integer) obj3 : null;
                final int iIntValue = num2 != null ? num2.intValue() : 0;
                Object obj4 = map != null ? map.get("pause_status") : null;
                Integer num3 = obj4 instanceof Integer ? (Integer) obj4 : null;
                final int iIntValue2 = num3 != null ? num3.intValue() : 0;
                Handler handler = hr7.this.q;
                final hr7 hr7Var3 = hr7.this;
                handler.post(new Runnable() { // from class: nr7
                    @Override // java.lang.Runnable
                    public final void run() {
                        hr7.e.onDataReceived$lambda$3(hr7Var3, iIntValue, iIntValue2);
                    }
                });
                return;
            }
            String str4 = "null cannot be cast to non-null type kotlin.Int";
            String str5 = "null cannot be cast to non-null type kotlin.Long";
            String str6 = "timestamp";
            if (i == 11) {
                if (map != null) {
                    hr7 hr7Var4 = hr7.this;
                    Object obj5 = map.get("timestamp");
                    nj7.checkNotNull(obj5, "null cannot be cast to non-null type kotlin.Long");
                    long jLongValue = ((Long) obj5).longValue();
                    Object obj6 = map.get("heart_rate");
                    nj7.checkNotNull(obj6, "null cannot be cast to non-null type kotlin.Int");
                    int iIntValue3 = ((Integer) obj6).intValue();
                    int[] iArrTimestampToIntArrayWithTimeZone = TimestampUtils.timestampToIntArrayWithTimeZone(jLongValue, TimeZone.getDefault());
                    int i20 = iArrTimestampToIntArrayWithTimeZone[0];
                    int i21 = iArrTimestampToIntArrayWithTimeZone[1];
                    int i22 = iArrTimestampToIntArrayWithTimeZone[2];
                    int i23 = iArrTimestampToIntArrayWithTimeZone[3];
                    int i24 = iArrTimestampToIntArrayWithTimeZone[4];
                    int i25 = iArrTimestampToIntArrayWithTimeZone[5];
                    zk8.d("JYRingDevice", "上传心率回复，设备端发给手机回复：timestamp:" + jLongValue + " , heartRate:" + iIntValue3);
                    fsa fsaVar = hr7Var4.Q;
                    if (fsaVar != null) {
                        fsaVar.getHeartRateOnce(i20, i21, i22, i23, i24, i25, iIntValue3);
                        eyf eyfVar2 = eyf.a;
                        return;
                    }
                    return;
                }
                return;
            }
            String str7 = "steps";
            if (i == 27) {
                if (map != null) {
                    final hr7 hr7Var5 = hr7.this;
                    Object obj7 = map.get("start_timestamp");
                    Long l = obj7 instanceof Long ? (Long) obj7 : null;
                    long jLongValue2 = l != null ? l.longValue() : 0L;
                    Object obj8 = map.get("current_timestamp");
                    Long l2 = obj8 instanceof Long ? (Long) obj8 : null;
                    long jLongValue3 = l2 != null ? l2.longValue() : 0L;
                    Object obj9 = map.get("sport_type");
                    Integer num4 = obj9 instanceof Integer ? (Integer) obj9 : null;
                    int iIntValue4 = num4 != null ? num4.intValue() : 0;
                    Object obj10 = map.get("duration");
                    Integer num5 = obj10 instanceof Integer ? (Integer) obj10 : null;
                    int iIntValue5 = num5 != null ? num5.intValue() : 0;
                    Object obj11 = map.get("steps");
                    Long l3 = obj11 instanceof Long ? (Long) obj11 : null;
                    long jLongValue4 = l3 != null ? l3.longValue() : 0L;
                    Object obj12 = map.get("calories");
                    Integer num6 = obj12 instanceof Integer ? (Integer) obj12 : null;
                    int iIntValue6 = num6 != null ? num6.intValue() : 0;
                    Object obj13 = map.get("distance");
                    Integer num7 = obj13 instanceof Integer ? (Integer) obj13 : null;
                    int iIntValue7 = num7 != null ? num7.intValue() : 0;
                    Object obj14 = map.get("heart_rate");
                    Integer num8 = obj14 instanceof Integer ? (Integer) obj14 : null;
                    int iIntValue8 = num8 != null ? num8.intValue() : 0;
                    Object obj15 = map.get("temperature_celsius");
                    Number number = obj15 instanceof Number ? (Number) obj15 : null;
                    float fFloatValue = number != null ? number.floatValue() : 0.0f;
                    Object obj16 = map.get("spo2");
                    Integer num9 = obj16 instanceof Integer ? (Integer) obj16 : null;
                    final y01 y01Var = new y01(jLongValue2, jLongValue3, iIntValue4, iIntValue5, jLongValue4, iIntValue6, iIntValue7, iIntValue8, fFloatValue, num9 != null ? num9.intValue() : 0);
                    hr7Var5.q.post(new Runnable() { // from class: or7
                        @Override // java.lang.Runnable
                        public final void run() {
                            hr7.e.onDataReceived$lambda$18$lambda$17(hr7Var5, y01Var);
                        }
                    });
                    return;
                }
                return;
            }
            if (i == 29) {
                if (map != null) {
                    hr7 hr7Var6 = hr7.this;
                    StringBuilder sb = new StringBuilder();
                    sb.append("获取详细计步数据:");
                    sb.append(map);
                    Object obj17 = map.get("timestamp");
                    nj7.checkNotNull(obj17, "null cannot be cast to non-null type kotlin.Long");
                    long jLongValue5 = ((Long) obj17).longValue();
                    Object obj18 = map.get("steps");
                    nj7.checkNotNull(obj18, "null cannot be cast to non-null type kotlin.Long");
                    long jLongValue6 = ((Long) obj18).longValue();
                    Object obj19 = map.get("distance");
                    nj7.checkNotNull(obj19, "null cannot be cast to non-null type kotlin.Int");
                    int iIntValue9 = ((Integer) obj19).intValue();
                    Object obj20 = map.get("calories");
                    nj7.checkNotNull(obj20, "null cannot be cast to non-null type kotlin.Int");
                    int iIntValue10 = ((Integer) obj20).intValue();
                    fsa fsaVar2 = hr7Var6.Q;
                    if (fsaVar2 != null) {
                        fsaVar2.getCurrentStepCount(jLongValue5, (int) jLongValue6, iIntValue9, iIntValue10);
                        eyf eyfVar3 = eyf.a;
                        return;
                    }
                    return;
                }
                return;
            }
            if (i == 40) {
                if (map != null) {
                    hr7 hr7Var7 = hr7.this;
                    Object obj21 = map.get("button_event");
                    if (obj21 != null) {
                        t96<Integer, eyf> onKeyDownDataListener = hr7Var7.getOnKeyDownDataListener();
                        if (onKeyDownDataListener != null) {
                            onKeyDownDataListener.invoke((Integer) obj21);
                            eyf eyfVar4 = eyf.a;
                        }
                        zk8.d("JYRingDevice", "按键事件，设备端发给手机回复：buttonEvent:" + obj21);
                    }
                    eyf eyfVar5 = eyf.a;
                    return;
                }
                return;
            }
            if (i == 45) {
                if (map != null) {
                    hr7 hr7Var8 = hr7.this;
                    Object obj22 = map.get("timestamp");
                    Long l4 = obj22 instanceof Long ? (Long) obj22 : null;
                    long jLongValue7 = l4 != null ? l4.longValue() : 0L;
                    if (jLongValue7 > 0) {
                        int[] iArrTimestampToIntArrayWithTimeZone2 = TimestampUtils.timestampToIntArrayWithTimeZone(jLongValue7, TimeZone.getDefault());
                        i3 = iArrTimestampToIntArrayWithTimeZone2[0];
                        i4 = iArrTimestampToIntArrayWithTimeZone2[1];
                        i2 = iArrTimestampToIntArrayWithTimeZone2[2];
                    } else {
                        i2 = 0;
                        i3 = 0;
                        i4 = 0;
                    }
                    zk8.d("JYRingDevice", "====健康记录====数据为空 (0x2D), date: " + i3 + "-" + i4 + "-" + i2);
                    fsa fsaVar3 = hr7Var8.Q;
                    if (fsaVar3 != null) {
                        fsaVar3.onHealthRecordSyncFinished(i3, i4, i2, true);
                        eyf eyfVar6 = eyf.a;
                        return;
                    }
                    return;
                }
                return;
            }
            if (i == 61) {
                Object obj23 = map != null ? map.get("offline_file_count") : null;
                Integer num10 = obj23 instanceof Integer ? (Integer) obj23 : null;
                final int iIntValue11 = num10 != null ? num10.intValue() : 0;
                Handler handler2 = hr7.this.q;
                final hr7 hr7Var9 = hr7.this;
                handler2.post(new Runnable() { // from class: tr7
                    @Override // java.lang.Runnable
                    public final void run() {
                        hr7.e.onDataReceived$lambda$25(hr7Var9, iIntValue11);
                    }
                });
                return;
            }
            if (i != 69) {
                Object obj24 = "calories";
                if (i == 33) {
                    String str8 = "null cannot be cast to non-null type kotlin.Int";
                    String str9 = "null cannot be cast to non-null type kotlin.Long";
                    Object obj25 = "timestamp";
                    if (map != null) {
                        hr7 hr7Var10 = hr7.this;
                        Object obj26 = map.get("totalPackets");
                        Integer num11 = obj26 instanceof Integer ? (Integer) obj26 : null;
                        int iIntValue12 = num11 != null ? num11.intValue() : 1;
                        Object obj27 = map.get("currentPacket");
                        Integer num12 = obj27 instanceof Integer ? (Integer) obj27 : null;
                        int iIntValue13 = num12 != null ? num12.intValue() : 1;
                        Object obj28 = map.get(FirebaseAnalytics.d.j0);
                        List list3 = obj28 instanceof List ? (List) obj28 : null;
                        Integer numValueOf = list3 != null ? Integer.valueOf(list3.size()) : null;
                        StringBuilder sb2 = new StringBuilder();
                        sb2.append("获取详细计步数据 包进度: ");
                        sb2.append(iIntValue13);
                        sb2.append(" / ");
                        sb2.append(iIntValue12);
                        sb2.append(" , items count: ");
                        sb2.append(numValueOf);
                        if (list3 != null) {
                            Iterator it = list3.iterator();
                            while (it.hasNext()) {
                                Map map2 = (Map) it.next();
                                Object obj29 = map2.get(obj25);
                                nj7.checkNotNull(obj29, str9);
                                long jLongValue8 = ((Long) obj29).longValue();
                                Object obj30 = map2.get(str7);
                                nj7.checkNotNull(obj30, str9);
                                String str10 = str7;
                                Iterator it2 = it;
                                long jLongValue9 = ((Long) obj30).longValue();
                                Object obj31 = map2.get("distance");
                                String str11 = str8;
                                nj7.checkNotNull(obj31, str11);
                                int iIntValue14 = ((Integer) obj31).intValue();
                                String str12 = str9;
                                Object obj32 = obj24;
                                Object obj33 = obj25;
                                Object obj34 = map2.get(obj32);
                                nj7.checkNotNull(obj34, str11);
                                int iIntValue15 = ((Integer) obj34).intValue();
                                Object obj35 = map2.get("duration");
                                nj7.checkNotNull(obj35, str11);
                                int iIntValue16 = ((Integer) obj35).intValue();
                                int[] iArrTimestampToIntArrayWithTimeZone3 = TimestampUtils.timestampToIntArrayWithTimeZone(jLongValue8, TimeZone.getDefault());
                                int i26 = iArrTimestampToIntArrayWithTimeZone3[0];
                                int i27 = iArrTimestampToIntArrayWithTimeZone3[1];
                                List list4 = list3;
                                int i28 = iArrTimestampToIntArrayWithTimeZone3[2];
                                int i29 = iIntValue13;
                                int i30 = iArrTimestampToIntArrayWithTimeZone3[3];
                                int i31 = iIntValue12;
                                int i32 = iArrTimestampToIntArrayWithTimeZone3[4];
                                int i33 = iArrTimestampToIntArrayWithTimeZone3[5];
                                fsa fsaVar4 = hr7Var10.Q;
                                if (fsaVar4 != null) {
                                    fsaVar4.getStepCountOnce(i26, i27, i28, i30, i32, i33, iIntValue16, (int) jLongValue9, iIntValue14, iIntValue15);
                                    eyf eyfVar7 = eyf.a;
                                }
                                zk8.d("JYRingDevice", "===详细计步数据，设备端发给手机回复：date:" + i26 + "-" + i27 + "-" + i28 + com.blankj.utilcode.util.f.z + i30 + " : " + i32 + " : " + i33 + " , stepCount:" + jLongValue9 + " , distance:" + iIntValue14 + " , calories:" + iIntValue15 + " , duration:" + iIntValue16);
                                it = it2;
                                list3 = list4;
                                str9 = str12;
                                str8 = str11;
                                obj25 = obj33;
                                str7 = str10;
                                hr7Var10 = hr7Var10;
                                obj24 = obj32;
                                iIntValue13 = i29;
                                iIntValue12 = i31;
                            }
                            list = list3;
                            obj = obj25;
                            str = str9;
                            hr7Var = hr7Var10;
                            eyf eyfVar8 = eyf.a;
                        } else {
                            list = list3;
                            obj = obj25;
                            str = str9;
                            hr7Var = hr7Var10;
                        }
                        if (iIntValue13 == iIntValue12) {
                            zk8.d("JYRingDevice", "详细计步数据 同步完成 (包序号 " + iIntValue13 + " == " + iIntValue12 + zx9.d);
                            if (list == null || list.isEmpty()) {
                                z = false;
                                i5 = 0;
                                i6 = 0;
                                i7 = 0;
                            } else {
                                z = false;
                                Object obj36 = ((Map) list.get(0)).get(obj);
                                nj7.checkNotNull(obj36, str);
                                int[] iArrTimestampToIntArrayWithTimeZone4 = TimestampUtils.timestampToIntArrayWithTimeZone(((Long) obj36).longValue(), TimeZone.getDefault());
                                int i34 = iArrTimestampToIntArrayWithTimeZone4[0];
                                i6 = iArrTimestampToIntArrayWithTimeZone4[1];
                                i7 = iArrTimestampToIntArrayWithTimeZone4[2];
                                i5 = i34;
                            }
                            fsa fsaVar5 = hr7Var.Q;
                            if (fsaVar5 != null) {
                                fsaVar5.onStepCountSyncDayFinished(i5, i6, i7, z);
                                eyf eyfVar9 = eyf.a;
                            }
                        }
                        eyf eyfVar10 = eyf.a;
                    }
                } else {
                    if (i != 34) {
                        if (i == 42) {
                            eVar = this;
                            if (map != null) {
                                hr7 hr7Var11 = hr7.this;
                                Object obj37 = map.get("timestamp");
                                Long l5 = obj37 instanceof Long ? (Long) obj37 : null;
                                long jLongValue10 = l5 != null ? l5.longValue() : 0L;
                                if (jLongValue10 > 0) {
                                    int[] iArrTimestampToIntArrayWithTimeZone5 = TimestampUtils.timestampToIntArrayWithTimeZone(jLongValue10, TimeZone.getDefault());
                                    i12 = iArrTimestampToIntArrayWithTimeZone5[0];
                                    i13 = iArrTimestampToIntArrayWithTimeZone5[1];
                                    i11 = iArrTimestampToIntArrayWithTimeZone5[2];
                                } else {
                                    i11 = 0;
                                    i12 = 0;
                                    i13 = 0;
                                }
                                zk8.d("JYRingDevice", "计步数据为空 (0x2A), date: " + i12 + "-" + i13 + "-" + i11);
                                fsa fsaVar6 = hr7Var11.Q;
                                if (fsaVar6 != null) {
                                    fsaVar6.onStepCountSyncDayFinished(i12, i13, i11, true);
                                    eyf eyfVar11 = eyf.a;
                                }
                            }
                        } else {
                            if (i != 43) {
                                switch (i) {
                                    case 23:
                                        eVar = this;
                                        zk8.d("JYRingDevice", "打开关闭血氧回复>>");
                                        break;
                                    case 24:
                                        eVar = this;
                                        if (map != null) {
                                            hr7 hr7Var12 = hr7.this;
                                            Object obj38 = map.get("timestamp");
                                            nj7.checkNotNull(obj38, "null cannot be cast to non-null type kotlin.Long");
                                            long jLongValue11 = ((Long) obj38).longValue();
                                            Object obj39 = map.get("spo2");
                                            nj7.checkNotNull(obj39, "null cannot be cast to non-null type kotlin.Int");
                                            int iIntValue17 = ((Integer) obj39).intValue();
                                            int[] iArrTimestampToIntArrayWithTimeZone6 = TimestampUtils.timestampToIntArrayWithTimeZone(jLongValue11, TimeZone.getDefault());
                                            int i35 = iArrTimestampToIntArrayWithTimeZone6[0];
                                            int i36 = iArrTimestampToIntArrayWithTimeZone6[1];
                                            int i37 = iArrTimestampToIntArrayWithTimeZone6[2];
                                            int i38 = iArrTimestampToIntArrayWithTimeZone6[3];
                                            int i39 = iArrTimestampToIntArrayWithTimeZone6[4];
                                            int i40 = iArrTimestampToIntArrayWithTimeZone6[5];
                                            zk8.d("JYRingDevice", "血氧数据，设备端发给手机回复：year:" + i35 + " , month:" + i36 + " , day:" + i37 + ", hour:" + i38 + " , minute:" + i39 + " , second:" + i40 + " , spo2:" + iIntValue17);
                                            fsa fsaVar7 = hr7Var12.Q;
                                            if (fsaVar7 != null) {
                                                fsaVar7.getBloodOxygenOnce(true, jLongValue11, i35, i36, i37, i38, i39, i40, iIntValue17);
                                                eyf eyfVar12 = eyf.a;
                                            }
                                        }
                                        break;
                                    case 25:
                                        eVar = this;
                                        zk8.d("JYRingDevice", "设备端回复:0019,血氧测试测试");
                                        fsa fsaVar8 = hr7.this.Q;
                                        if (fsaVar8 != null) {
                                            fsaVar8.setBloodStatus(false);
                                            eyf eyfVar13 = eyf.a;
                                        }
                                        break;
                                    default:
                                        switch (i) {
                                            case 36:
                                                eVar = this;
                                                if (map != null) {
                                                    hr7 hr7Var13 = hr7.this;
                                                    Object obj40 = map.get("totalPackets");
                                                    Integer num13 = obj40 instanceof Integer ? (Integer) obj40 : null;
                                                    int iIntValue18 = num13 != null ? num13.intValue() : 1;
                                                    Object obj41 = map.get("currentPacket");
                                                    Integer num14 = obj41 instanceof Integer ? (Integer) obj41 : null;
                                                    int iIntValue19 = num14 != null ? num14.intValue() : 1;
                                                    Object obj42 = map.get(FirebaseAnalytics.d.j0);
                                                    List<Map> list5 = obj42 instanceof List ? (List) obj42 : null;
                                                    if (list5 != null) {
                                                        for (Map map3 : list5) {
                                                            Object obj43 = map3.get("timestamp");
                                                            nj7.checkNotNull(obj43, "null cannot be cast to non-null type kotlin.Long");
                                                            int[] iArrTimestampToIntArrayWithTimeZone7 = TimestampUtils.timestampToIntArrayWithTimeZone(((Long) obj43).longValue(), TimeZone.getDefault());
                                                            int i41 = iArrTimestampToIntArrayWithTimeZone7[0];
                                                            int i42 = iArrTimestampToIntArrayWithTimeZone7[1];
                                                            int i43 = iArrTimestampToIntArrayWithTimeZone7[2];
                                                            int i44 = iArrTimestampToIntArrayWithTimeZone7[3];
                                                            int i45 = iArrTimestampToIntArrayWithTimeZone7[4];
                                                            int i46 = iArrTimestampToIntArrayWithTimeZone7[5];
                                                            Object obj44 = map3.get("heart_rate");
                                                            Integer num15 = obj44 instanceof Integer ? (Integer) obj44 : null;
                                                            int iIntValue20 = num15 != null ? num15.intValue() : 0;
                                                            Object obj45 = map3.get("spo2");
                                                            Integer num16 = obj45 instanceof Integer ? (Integer) obj45 : null;
                                                            int iIntValue21 = num16 != null ? num16.intValue() : 0;
                                                            Object obj46 = map3.get("temperature_tenths");
                                                            Integer num17 = obj46 instanceof Integer ? (Integer) obj46 : null;
                                                            int iIntValue22 = num17 != null ? num17.intValue() : 0;
                                                            fsa fsaVar9 = hr7Var13.Q;
                                                            if (fsaVar9 != null) {
                                                                fsaVar9.getHealthRecordOnce(i41, i42, i43, i44, i45, i46, iIntValue20, iIntValue21, iIntValue22);
                                                                eyf eyfVar14 = eyf.a;
                                                            }
                                                        }
                                                        eyf eyfVar15 = eyf.a;
                                                    }
                                                    if (iIntValue19 == iIntValue18) {
                                                        if (list5 == null || list5.isEmpty()) {
                                                            z3 = false;
                                                            i17 = 0;
                                                            i18 = 0;
                                                            i19 = 0;
                                                        } else {
                                                            z3 = false;
                                                            Object obj47 = ((Map) list5.get(0)).get("timestamp");
                                                            nj7.checkNotNull(obj47, "null cannot be cast to non-null type kotlin.Long");
                                                            int[] iArrTimestampToIntArrayWithTimeZone8 = TimestampUtils.timestampToIntArrayWithTimeZone(((Long) obj47).longValue(), TimeZone.getDefault());
                                                            int i47 = iArrTimestampToIntArrayWithTimeZone8[0];
                                                            i18 = iArrTimestampToIntArrayWithTimeZone8[1];
                                                            i19 = iArrTimestampToIntArrayWithTimeZone8[2];
                                                            i17 = i47;
                                                        }
                                                        fsa fsaVar10 = hr7Var13.Q;
                                                        if (fsaVar10 != null) {
                                                            fsaVar10.onHealthRecordSyncFinished(i17, i18, i19, z3);
                                                            eyf eyfVar16 = eyf.a;
                                                        }
                                                    }
                                                    eyf eyfVar17 = eyf.a;
                                                }
                                                break;
                                            case 37:
                                                eVar = this;
                                                if (map != null) {
                                                    final hr7 hr7Var14 = hr7.this;
                                                    hr7Var14.q.post(new Runnable() { // from class: lr7
                                                        @Override // java.lang.Runnable
                                                        public final void run() {
                                                            hr7.e.onDataReceived$lambda$1$lambda$0(map, hr7Var14);
                                                        }
                                                    });
                                                }
                                                break;
                                            case 38:
                                                eVar = this;
                                                Object obj48 = map != null ? map.get("result") : null;
                                                Integer num18 = obj48 instanceof Integer ? (Integer) obj48 : null;
                                                final int iIntValue23 = num18 != null ? num18.intValue() : 0;
                                                Handler handler3 = hr7.this.q;
                                                final hr7 hr7Var15 = hr7.this;
                                                handler3.post(new Runnable() { // from class: mr7
                                                    @Override // java.lang.Runnable
                                                    public final void run() {
                                                        hr7.e.onDataReceived$lambda$2(hr7Var15, iIntValue23);
                                                    }
                                                });
                                                break;
                                            default:
                                                switch (i) {
                                                    case 47:
                                                        eVar = this;
                                                        Object obj49 = map != null ? map.get("audio_state") : null;
                                                        Integer num19 = obj49 instanceof Integer ? (Integer) obj49 : null;
                                                        final int iIntValue24 = num19 != null ? num19.intValue() : 0;
                                                        Object obj50 = map != null ? map.get("ext_value") : null;
                                                        Integer num20 = obj50 instanceof Integer ? (Integer) obj50 : null;
                                                        final int iIntValue25 = num20 != null ? num20.intValue() : 0;
                                                        Handler handler4 = hr7.this.q;
                                                        final hr7 hr7Var16 = hr7.this;
                                                        handler4.post(new Runnable() { // from class: pr7
                                                            @Override // java.lang.Runnable
                                                            public final void run() {
                                                                hr7.e.onDataReceived$lambda$20(iIntValue24, hr7Var16, i, iIntValue25);
                                                            }
                                                        });
                                                        break;
                                                    case 48:
                                                    case 49:
                                                        Object obj51 = map != null ? map.get("final_state") : null;
                                                        Integer num21 = obj51 instanceof Integer ? (Integer) obj51 : null;
                                                        final int iIntValue26 = num21 != null ? num21.intValue() : 0;
                                                        Object obj52 = map != null ? map.get("action") : null;
                                                        Integer num22 = obj52 instanceof Integer ? (Integer) obj52 : null;
                                                        final int iIntValue27 = num22 != null ? num22.intValue() : 0;
                                                        eVar = this;
                                                        Handler handler5 = hr7.this.q;
                                                        final hr7 hr7Var17 = hr7.this;
                                                        handler5.post(new Runnable() { // from class: qr7
                                                            @Override // java.lang.Runnable
                                                            public final void run() {
                                                                hr7.e.onDataReceived$lambda$21(hr7Var17, i, iIntValue26, iIntValue27);
                                                            }
                                                        });
                                                        break;
                                                    case 50:
                                                    case 51:
                                                    case 52:
                                                        if (map != null) {
                                                            final hr7 hr7Var18 = hr7.this;
                                                            w80 w80Var = i != 51 ? i != 52 ? w80.ONLINE_RECORDING : w80.OFFLINE_SYNC : w80.AI_DIALOG;
                                                            Object obj53 = map.get("totalPackets");
                                                            Integer num23 = obj53 instanceof Integer ? (Integer) obj53 : null;
                                                            int iIntValue28 = num23 != null ? num23.intValue() : 0;
                                                            Object obj54 = map.get("currentPacket");
                                                            Integer num24 = obj54 instanceof Integer ? (Integer) obj54 : null;
                                                            int iIntValue29 = num24 != null ? num24.intValue() : 0;
                                                            Object obj55 = map.get("raw_payload");
                                                            byte[] bArr = obj55 instanceof byte[] ? (byte[]) obj55 : null;
                                                            int length = bArr != null ? bArr.length : 0;
                                                            Object obj56 = map.get("timestamp");
                                                            Long l6 = obj56 instanceof Long ? (Long) obj56 : null;
                                                            long jLongValue12 = l6 != null ? l6.longValue() : 0L;
                                                            Object obj57 = map.get("frame_count");
                                                            Integer num25 = obj57 instanceof Integer ? (Integer) obj57 : null;
                                                            int iIntValue30 = num25 != null ? num25.intValue() : 0;
                                                            Object obj58 = map.get("opus_frames");
                                                            List listEmptyList = obj58 instanceof List ? (List) obj58 : null;
                                                            if (listEmptyList == null) {
                                                                listEmptyList = h42.emptyList();
                                                            }
                                                            List list6 = listEmptyList;
                                                            Object obj59 = map.get("raw_payload");
                                                            byte[] bArr2 = obj59 instanceof byte[] ? (byte[]) obj59 : null;
                                                            if (bArr2 == null) {
                                                                bArr2 = new byte[0];
                                                            }
                                                            byte[] bArr3 = bArr2;
                                                            Object obj60 = map.get("streaming");
                                                            Boolean bool = obj60 instanceof Boolean ? (Boolean) obj60 : null;
                                                            final gv3 gv3Var = new gv3(i, w80Var, iIntValue28, iIntValue29, length, jLongValue12, iIntValue30, list6, bArr3, bool != null ? bool.booleanValue() : false);
                                                            if (w80Var == w80.OFFLINE_SYNC) {
                                                                zk8.d("JYRingDevice", "====离线数据打印====数据包 (0x0034), packet: " + gv3Var);
                                                            } else {
                                                                zk8.d("JYRingDevice", "====在线/Ai对话 数据打印====数据包 (0x0032/0x0033), packet: " + gv3Var);
                                                            }
                                                            hr7Var18.q.post(new Runnable() { // from class: rr7
                                                                @Override // java.lang.Runnable
                                                                public final void run() {
                                                                    hr7.e.onDataReceived$lambda$23$lambda$22(hr7Var18, gv3Var);
                                                                }
                                                            });
                                                        }
                                                        break;
                                                    case 53:
                                                        Handler handler6 = hr7.this.q;
                                                        final hr7 hr7Var19 = hr7.this;
                                                        handler6.post(new Runnable() { // from class: sr7
                                                            @Override // java.lang.Runnable
                                                            public final void run() {
                                                                hr7.e.onDataReceived$lambda$24(hr7Var19);
                                                            }
                                                        });
                                                        break;
                                                    case 54:
                                                        Object obj61 = map != null ? map.get("remaining_file_count") : null;
                                                        Integer num26 = obj61 instanceof Integer ? (Integer) obj61 : null;
                                                        final int iIntValue31 = num26 != null ? num26.intValue() : 0;
                                                        Handler handler7 = hr7.this.q;
                                                        final hr7 hr7Var20 = hr7.this;
                                                        handler7.post(new Runnable() { // from class: jr7
                                                            @Override // java.lang.Runnable
                                                            public final void run() {
                                                                hr7.e.onDataReceived$lambda$26(hr7Var20, iIntValue31);
                                                            }
                                                        });
                                                        break;
                                                    case 55:
                                                        Object obj62 = map != null ? map.get("remote_recording_enabled") : null;
                                                        Boolean bool2 = obj62 instanceof Boolean ? (Boolean) obj62 : null;
                                                        boolean zBooleanValue = bool2 != null ? bool2.booleanValue() : false;
                                                        Object obj63 = map != null ? map.get("recording_storage_enabled") : null;
                                                        Boolean bool3 = obj63 instanceof Boolean ? (Boolean) obj63 : null;
                                                        boolean zBooleanValue2 = bool3 != null ? bool3.booleanValue() : false;
                                                        Object obj64 = map != null ? map.get("alarm_supported") : null;
                                                        Boolean bool4 = obj64 instanceof Boolean ? (Boolean) obj64 : null;
                                                        boolean zBooleanValue3 = bool4 != null ? bool4.booleanValue() : false;
                                                        Object obj65 = map != null ? map.get("classic_bt_supported") : null;
                                                        Boolean bool5 = obj65 instanceof Boolean ? (Boolean) obj65 : null;
                                                        boolean zBooleanValue4 = bool5 != null ? bool5.booleanValue() : false;
                                                        if (zBooleanValue2) {
                                                            hr7.this.H = 150L;
                                                        }
                                                        hr7 hr7Var21 = hr7.this;
                                                        hr7Var21.o = zBooleanValue3;
                                                        hr7Var21.p = zBooleanValue4;
                                                        zk8.d("JYRingDevice", "获取设备功能项 remoteRecordingEnabled:" + zBooleanValue + " recordingStorageEnabled:" + zBooleanValue2 + " classicBtSupported:" + zBooleanValue4 + " alarmSupported:" + zBooleanValue3);
                                                        oa6<Boolean, Boolean, Boolean, Boolean, eyf> deviceFeatureListener = hr7.this.getDeviceFeatureListener();
                                                        if (deviceFeatureListener != null) {
                                                            deviceFeatureListener.invoke(Boolean.valueOf(zBooleanValue), Boolean.valueOf(zBooleanValue2), Boolean.valueOf(hr7.this.o), Boolean.valueOf(hr7.this.p));
                                                            eyf eyfVar18 = eyf.a;
                                                        }
                                                        hr7 hr7Var22 = hr7.this;
                                                        hr7Var22.n = zBooleanValue2;
                                                        hr7Var22.startAppHeartbeat();
                                                        break;
                                                    default:
                                                        switch (i) {
                                                            case 65:
                                                                Object obj66 = map != null ? map.get("alarm_set_success") : null;
                                                                Boolean bool6 = obj66 instanceof Boolean ? (Boolean) obj66 : null;
                                                                zk8.d("JYRingDevice", "设置闹钟回复 success:" + (bool6 != null ? bool6.booleanValue() : false) + " result:" + (map != null ? map.get("alarm_set_result") : null));
                                                                break;
                                                            case 66:
                                                                hr7.this.handleClassicBtConnectRequest(map);
                                                                break;
                                                            case 67:
                                                                hr7.this.handleDeviceUnbindResponse(map);
                                                                break;
                                                        }
                                                        break;
                                                }
                                                break;
                                        }
                                        break;
                                }
                                return;
                            }
                            eVar = this;
                            if (map != null) {
                                hr7 hr7Var23 = hr7.this;
                                Object obj67 = map.get("timestamp");
                                Long l7 = obj67 instanceof Long ? (Long) obj67 : null;
                                long jLongValue13 = l7 != null ? l7.longValue() : 0L;
                                if (jLongValue13 > 0) {
                                    int[] iArrTimestampToIntArrayWithTimeZone9 = TimestampUtils.timestampToIntArrayWithTimeZone(jLongValue13, TimeZone.getDefault());
                                    i15 = iArrTimestampToIntArrayWithTimeZone9[0];
                                    i16 = iArrTimestampToIntArrayWithTimeZone9[1];
                                    i14 = iArrTimestampToIntArrayWithTimeZone9[2];
                                } else {
                                    i14 = 0;
                                    i15 = 0;
                                    i16 = 0;
                                }
                                zk8.d("JYRingDevice", "====睡眠数据====睡眠数据为空 (0x2B), date: " + i15 + "-" + i16 + "-" + i14);
                                fsa fsaVar11 = hr7Var23.Q;
                                if (fsaVar11 != null) {
                                    fsaVar11.onSleepDataSyncFinished(i15, i16, i14, true);
                                    eyf eyfVar19 = eyf.a;
                                }
                            }
                        }
                        return;
                    }
                    if (map != null) {
                        hr7 hr7Var24 = hr7.this;
                        Object obj68 = map.get("totalPackets");
                        Integer num27 = obj68 instanceof Integer ? (Integer) obj68 : null;
                        int iIntValue32 = num27 != null ? num27.intValue() : 1;
                        Object obj69 = map.get("currentPacket");
                        Integer num28 = obj69 instanceof Integer ? (Integer) obj69 : null;
                        int iIntValue33 = num28 != null ? num28.intValue() : 1;
                        Object obj70 = map.get(FirebaseAnalytics.d.j0);
                        List list7 = obj70 instanceof List ? (List) obj70 : null;
                        Integer numValueOf2 = list7 != null ? Integer.valueOf(list7.size()) : null;
                        StringBuilder sb3 = new StringBuilder();
                        sb3.append("获取详细睡眠数据 包进度: ");
                        sb3.append(iIntValue33);
                        sb3.append(" / ");
                        sb3.append(iIntValue32);
                        sb3.append(" , items count: ");
                        sb3.append(numValueOf2);
                        if (list7 != null) {
                            Iterator it3 = list7.iterator();
                            while (it3.hasNext()) {
                                Map map4 = (Map) it3.next();
                                Object obj71 = map4.get(str6);
                                nj7.checkNotNull(obj71, str5);
                                long jLongValue14 = ((Long) obj71).longValue();
                                Object obj72 = map4.get("sleepQuality");
                                nj7.checkNotNull(obj72, str4);
                                int iIntValue34 = ((Integer) obj72).intValue();
                                Iterator it4 = it3;
                                Object obj73 = map4.get("moveIntensity");
                                nj7.checkNotNull(obj73, str4);
                                int iIntValue35 = ((Integer) obj73).intValue();
                                int[] iArrTimestampToIntArrayWithTimeZone10 = TimestampUtils.timestampToIntArrayWithTimeZone(jLongValue14, TimeZone.getDefault());
                                int i48 = iArrTimestampToIntArrayWithTimeZone10[0];
                                String str13 = str4;
                                int i49 = iArrTimestampToIntArrayWithTimeZone10[1];
                                int i50 = iArrTimestampToIntArrayWithTimeZone10[2];
                                String str14 = str5;
                                int i51 = iArrTimestampToIntArrayWithTimeZone10[3];
                                String str15 = str6;
                                int i52 = iArrTimestampToIntArrayWithTimeZone10[4];
                                int i53 = iArrTimestampToIntArrayWithTimeZone10[5];
                                fsa fsaVar12 = hr7Var24.Q;
                                if (fsaVar12 != null) {
                                    fsaVar12.getSleepDataOnce(i48, i49, i50, i51, i52, i53, iIntValue34, iIntValue35);
                                    eyf eyfVar20 = eyf.a;
                                }
                                zk8.d("JYRingDevice", "====睡眠数据====详细睡眠数据，设备端发给手机回复：date:" + i48 + "-" + i49 + "-" + i50 + com.blankj.utilcode.util.f.z + i51 + " : " + i52 + " : " + i53 + " , sleepQuality:" + iIntValue34 + " ,睡眠质量中文文描述:" + new String[]{"清醒", "清醒", "眼动", "浅睡", "深睡"}[iIntValue34] + " , moveIntensity:" + iIntValue35 + " ,体动强度中文描述" + new String[]{"低", "中", "高"}[iIntValue35]);
                                it3 = it4;
                                list7 = list7;
                                hr7Var24 = hr7Var24;
                                iIntValue32 = iIntValue32;
                                iIntValue33 = iIntValue33;
                                str4 = str13;
                                str5 = str14;
                                str6 = str15;
                            }
                            hr7Var2 = hr7Var24;
                            list2 = list7;
                            str2 = str5;
                            str3 = str6;
                            eyf eyfVar21 = eyf.a;
                        } else {
                            hr7Var2 = hr7Var24;
                            list2 = list7;
                            str2 = "null cannot be cast to non-null type kotlin.Long";
                            str3 = "timestamp";
                        }
                        if (iIntValue33 == iIntValue32) {
                            zk8.d("JYRingDevice", "====睡眠数据====详细睡眠数据 同步完成 (包序号 " + iIntValue33 + " == " + iIntValue32 + zx9.d);
                            if (list2 == null || list2.isEmpty()) {
                                z2 = false;
                                i8 = 0;
                                i9 = 0;
                                i10 = 0;
                            } else {
                                z2 = false;
                                Object obj74 = ((Map) list2.get(0)).get(str3);
                                nj7.checkNotNull(obj74, str2);
                                int[] iArrTimestampToIntArrayWithTimeZone11 = TimestampUtils.timestampToIntArrayWithTimeZone(((Long) obj74).longValue(), TimeZone.getDefault());
                                int i54 = iArrTimestampToIntArrayWithTimeZone11[0];
                                i9 = iArrTimestampToIntArrayWithTimeZone11[1];
                                i10 = iArrTimestampToIntArrayWithTimeZone11[2];
                                i8 = i54;
                            }
                            fsa fsaVar13 = hr7Var2.Q;
                            if (fsaVar13 != null) {
                                fsaVar13.onSleepDataSyncFinished(i8, i9, i10, z2);
                                eyf eyfVar22 = eyf.a;
                            }
                        }
                        eyf eyfVar23 = eyf.a;
                    }
                }
            } else {
                Object obj75 = map != null ? map.get("alarms") : null;
                List listEmptyList2 = obj75 instanceof List ? (List) obj75 : null;
                if (listEmptyList2 == null) {
                    listEmptyList2 = h42.emptyList();
                }
                CardManager2.notifyAlarmListChanged(listEmptyList2);
            }
        }

        @Override // tz6.a
        public void onError(final String str) {

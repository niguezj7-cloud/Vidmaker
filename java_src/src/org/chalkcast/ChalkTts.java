package org.chalkcast;

import android.content.Context;
import android.os.Build;
import android.os.Bundle;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import java.util.Locale;

/**
 * Thin wrapper around android.speech.tts.TextToSpeech that exposes word-level
 * progress (onRangeStart, API 26+) to Python.  UtteranceProgressListener is an
 * abstract class, which pyjnius cannot subclass, hence this shim.
 */
public class ChalkTts {
    private TextToSpeech tts;
    private final TtsCallback cb;
    private volatile boolean ready = false;

    public ChalkTts(Context ctx, TtsCallback callback) {
        this.cb = callback;
        tts = new TextToSpeech(ctx, new TextToSpeech.OnInitListener() {
            @Override
            public void onInit(int status) {
                ready = (status == TextToSpeech.SUCCESS);
                if (ready) {
                    tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                        @Override public void onStart(String id) { cb.onStart(id); }
                        @Override public void onDone(String id) { cb.onDone(id); }
                        @Override public void onError(String id) { cb.onError(id); }
                        @Override public void onError(String id, int code) { cb.onError(id); }
                        @Override public void onRangeStart(String id, int start, int end, int frame) {
                            cb.onRange(id, start, end);
                        }
                    });
                }
                cb.onReady(ready);
            }
        });
    }

    public boolean hasRanges() { return Build.VERSION.SDK_INT >= 26; }
    public boolean isReady() { return ready; }
    public void setRate(float r) { if (ready) tts.setSpeechRate(r); }
    public void setPitch(float p) { if (ready) tts.setPitch(p); }
    public void setLanguage(String tag) { if (ready) tts.setLanguage(Locale.forLanguageTag(tag)); }

    public void speak(String text, String id) {
        if (!ready) { cb.onError(id); return; }
        Bundle params = new Bundle();
        tts.speak(text, TextToSpeech.QUEUE_FLUSH, params, id);
    }

    public void stop() { if (tts != null) tts.stop(); }
    public void shutdown() { if (tts != null) { tts.stop(); tts.shutdown(); tts = null; } }
}

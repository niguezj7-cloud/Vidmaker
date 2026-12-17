package org.chalkcast;

/** Implemented from Python (pyjnius PythonJavaClass); called on Android binder threads. */
public interface TtsCallback {
    void onReady(boolean ok);
    void onStart(String id);
    void onRange(String id, int start, int end);   // character range of the word about to be spoken
    void onDone(String id);
    void onError(String id);
}

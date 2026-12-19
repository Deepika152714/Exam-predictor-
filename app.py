def generate_smart(key, prompt):
    client = genai.Client(api_key=key)
    candidates = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.0-flash"]
    try:
        for m in client.models.list():
            name = m.name.replace("models/", "")
            actions = getattr(m, "supported_actions", ()) or ()
            if (
                "gemini" in name
                and "flash" in name
                and "image" not in name
                and "audio" not in name
                and (not actions or "generateContent" in actions)
                and name not in candidates
            ):
                candidates.append(name)
    except Exception:
        pass

    last_error = None
    for model_name in candidates:
        for _ in range(2):
            try:
                res = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config={"response_mime_type": "application/json"},
                )
                return res.text
            except Exception as err:
                last_error = err
                msg = str(err)
                if any(code in msg for code in ("503", "UNAVAILABLE", "429")):
                    time.sleep(2)
                    continue
                break
    raise last_error

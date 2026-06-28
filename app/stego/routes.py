import os
import tempfile

from flask import (
    Blueprint, render_template, request, redirect, url_for, flash,
    current_app, send_from_directory, jsonify, abort
)
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models import AudioJob
from app.stego_algorithms import get_algorithm
from app.stego_algorithms.crypto_utils import encrypt_message, decrypt_message, is_encrypted
from app.utils import allowed_audio_file, unique_filename, user_upload_dir

stego_bp = Blueprint("stego", __name__, url_prefix="/stego")


def _save_upload(file_storage):
    """Validate and save an uploaded .wav file to the user's folder. Returns the saved path."""
    if not file_storage or file_storage.filename == "":
        raise ValueError("Please choose an audio file.")

    filename = secure_filename(file_storage.filename)
    allowed = current_app.config["ALLOWED_EXTENSIONS"]

    if not allowed_audio_file(filename, allowed):
        raise ValueError(
            "Only WAV files are supported. LSB and Phase Coding both hide data in the raw "
            "audio samples, and that data does not survive MP3's lossy compression - so a "
            "'hidden' message in an MP3 would be destroyed the moment the file is saved. "
            "Convert your file to WAV first, then upload it here."
        )

    folder = user_upload_dir(current_app.config["UPLOAD_FOLDER"], current_user.id)
    saved_name = unique_filename(filename)
    saved_path = os.path.join(folder, saved_name)
    file_storage.save(saved_path)
    return saved_path, filename


@stego_bp.route("/encode", methods=["GET", "POST"])
@login_required
def encode():
    result_job = None
    done_id = request.args.get("done")
    if done_id:
        result_job = AudioJob.query.filter_by(id=done_id, user_id=current_user.id, action="encode").first()

    if request.method == "POST":
        message = request.form.get("message", "")
        algorithm = request.form.get("algorithm", "lsb")
        password = request.form.get("password", "").strip()
        uploaded_path = None

        try:
            if not message:
                raise ValueError("Enter a message to hide.")
            if password and algorithm == "phase":
                raise ValueError(
                    "Phase Coding can only hide about 95 characters in total, and an encrypted "
                    "message needs more room than that just for its encryption overhead. "
                    "Choose 'Least Significant Bit' if you want password protection, or remove "
                    "the password to use Phase Coding."
                )

            uploaded_path, original_name = _save_upload(request.files.get("audio_file"))

            payload = encrypt_message(message, password) if password else message

            algo = get_algorithm(algorithm)
            output_name = f"encoded-{algorithm}-{secure_filename(original_name)}"
            folder = user_upload_dir(current_app.config["UPLOAD_FOLDER"], current_user.id)
            output_path = os.path.join(folder, unique_filename(output_name))

            algo.encode_audio(uploaded_path, payload, output_path)

            job = AudioJob(
                user_id=current_user.id,
                action="encode",
                algorithm=algorithm,
                encrypted=bool(password),
                source_filename=original_name,
                output_filename=output_name,
                stored_path=output_path,
                message_length=len(message),
            )
            db.session.add(job)
            db.session.commit()

            # the raw upload is no longer needed once we have the encoded output
            if os.path.exists(uploaded_path):
                os.remove(uploaded_path)

            flash("Your message is hidden inside the audio file. Download it below.", "success")
            return redirect(url_for("stego.encode", done=job.id))

        except ValueError as exc:
            if uploaded_path and os.path.exists(uploaded_path):
                os.remove(uploaded_path)
            flash(str(exc), "error")
        except Exception:
            if uploaded_path and os.path.exists(uploaded_path):
                os.remove(uploaded_path)
            flash("Something went wrong while encoding this file. Please try a different file.", "error")

    return render_template(
        "encode.html",
        result_job=result_job,
        phase_max_chars=current_app.config["PHASE_CODING_MAX_CHARS"],
    )


@stego_bp.route("/decode", methods=["GET", "POST"])
@login_required
def decode():
    decoded_message = None
    needs_password = False

    if request.method == "POST":
        algorithm = request.form.get("algorithm", "lsb")
        password = request.form.get("password", "").strip()
        uploaded_path = None

        try:
            uploaded_path, original_name = _save_upload(request.files.get("audio_file"))

            algo = get_algorithm(algorithm)
            raw_payload = algo.decode_audio(uploaded_path)

            if is_encrypted(raw_payload) and not password:
                needs_password = True
                flash("This message is password protected. Enter the password and try again.", "info")
            else:
                decoded_message = decrypt_message(raw_payload, password) if is_encrypted(raw_payload) else raw_payload

                job = AudioJob(
                    user_id=current_user.id,
                    action="decode",
                    algorithm=algorithm,
                    encrypted=is_encrypted(raw_payload),
                    source_filename=original_name,
                    message_preview=decoded_message[:120],
                    message_length=len(decoded_message),
                )
                db.session.add(job)
                db.session.commit()
                flash("Message decoded successfully.", "success")

        except ValueError as exc:
            flash(str(exc), "error")
        except Exception:
            flash("Could not read a hidden message from this file. Check the file and algorithm.", "error")
        finally:
            if uploaded_path and os.path.exists(uploaded_path):
                os.remove(uploaded_path)

    return render_template("decode.html", decoded_message=decoded_message, needs_password=needs_password)


@stego_bp.route("/history")
@login_required
def history():
    jobs = current_user.files.order_by(AudioJob.created_at.desc()).all()
    return render_template("history.html", jobs=jobs)


@stego_bp.route("/download/<int:job_id>")
@login_required
def download(job_id):
    job = AudioJob.query.filter_by(id=job_id, user_id=current_user.id, action="encode").first()
    if not job or not job.stored_path or not os.path.exists(job.stored_path):
        abort(404)

    directory, filename = os.path.split(job.stored_path)
    return send_from_directory(directory, filename, as_attachment=True, download_name=job.output_filename)


@stego_bp.route("/preview/<int:job_id>")
@login_required
def preview(job_id):
    """Stream an encoded file inline so it can be played in an <audio> tag."""
    job = AudioJob.query.filter_by(id=job_id, user_id=current_user.id, action="encode").first()
    if not job or not job.stored_path or not os.path.exists(job.stored_path):
        abort(404)

    directory, filename = os.path.split(job.stored_path)
    return send_from_directory(directory, filename, mimetype="audio/wav")


@stego_bp.route("/delete/<int:job_id>", methods=["POST"])
@login_required
def delete(job_id):
    job = AudioJob.query.filter_by(id=job_id, user_id=current_user.id).first()
    if not job:
        abort(404)

    if job.stored_path and os.path.exists(job.stored_path):
        os.remove(job.stored_path)

    db.session.delete(job)
    db.session.commit()
    flash("File removed from your history.", "info")
    return redirect(url_for("stego.history"))


@stego_bp.route("/api/audio-info", methods=["POST"])
@login_required
def audio_info():
    """Given an uploaded WAV file, return how many characters it can hide."""
    file_storage = request.files.get("audio_file")
    if not file_storage or file_storage.filename == "":
        return jsonify({"error": "No file provided."}), 400

    filename = secure_filename(file_storage.filename)
    if not allowed_audio_file(filename, current_app.config["ALLOWED_EXTENSIONS"]):
        return jsonify({"error": "Only WAV files are supported."}), 400

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            file_storage.save(tmp.name)
            tmp_path = tmp.name

        lsb_capacity = get_algorithm("lsb").capacity_chars(tmp_path)
        phase_capacity = min(
            get_algorithm("phase").capacity_chars(tmp_path),
            current_app.config["PHASE_CODING_MAX_CHARS"],
        )
        return jsonify({"lsb_capacity": lsb_capacity, "phase_capacity": phase_capacity})
    except Exception:
        return jsonify({"error": "Could not read this audio file."}), 400
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)

"""Command-line entry point for GeneWeaver sequence analysis."""

import argparse
import json

from alignment.baseline import match_guide_to_target
from backend.exceptions import handle_exception
from backend.config import load_config
from backend.logging_config import logger
from backend.schemas import AnalysisRequest, AnalysisResponse
from backend.serialization import response_to_json, response_to_dict
from backend.output import write_json_output
from backend.validation import validate_analysis_request
from backend.workflow import run_fasta_workflow


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""

    parser = argparse.ArgumentParser(
        description="GeneWeaver sequence analysis CLI"
    )

    guide_group = parser.add_mutually_exclusive_group(required=True)
    guide_group.add_argument("--guide", help="Guide DNA sequence")
    guide_group.add_argument("--guide-file", help="Guide FASTA file")

    target_group = parser.add_mutually_exclusive_group(required=True)
    target_group.add_argument("--target", help="Target DNA sequence")
    target_group.add_argument("--target-file", help="Target FASTA file")

    parser.add_argument(
        "--algorithm",
        default=None,
        choices=["global", "local"],
        help="Analysis algorithm",
    )
    parser.add_argument("--config", help="Path to JSON configuration file")
    parser.add_argument("--request-id", help="Optional request identifier")
    parser.add_argument("--output-dir", help="Directory to save JSON results")
    parser.add_argument("--match-score", type=float, default=None)
    parser.add_argument("--mismatch-score", type=float, default=None)
    parser.add_argument("--minimum-score", type=float, default=None)

    return parser


def main(argv=None) -> int:
    """Run sequence analysis and print a JSON response."""

    parser = build_parser()
    args = parser.parse_args(argv)

    using_guide_file = args.guide_file is not None
    using_target_file = args.target_file is not None

    if using_guide_file != using_target_file:
        parser.error(
            "--guide-file and --target-file must be used together; "
            "otherwise use --guide and --target."
        )

    try:
        config = load_config(args.config)
        config.match_score = (
            args.match_score
            if args.match_score is not None
            else config.match_score
        )
        config.mismatch_score = (
            args.mismatch_score
            if args.mismatch_score is not None
            else config.mismatch_score
        )
        config.minimum_score = (
            args.minimum_score
            if args.minimum_score is not None
            else config.minimum_score
        )
        algorithm = args.algorithm or config.default_algorithm

        logger.info(
            "Sequence analysis started",
            extra={"request_id": args.request_id},
        )

        if using_guide_file:
            response = run_fasta_workflow(
                args.guide_file,
                args.target_file,
                config=config,
            )
            response["request_id"] = args.request_id
            exit_code = 0 if response["success"] else 2

        else:
            request = AnalysisRequest(
                guide_sequence=args.guide,
                target_sequence=args.target,
                algorithm=algorithm,
                request_id=args.request_id,
                match_score=args.match_score,
                mismatch_score=args.mismatch_score,
                minimum_score=args.minimum_score,
            )

            validated_request = validate_analysis_request(
                request, config
            )

            result = match_guide_to_target(
                validated_request.guide_sequence,
                validated_request.target_sequence,
                match_score=validated_request.match_score,
                mismatch_score=validated_request.mismatch_score,
                minimum_score=validated_request.minimum_score,
            )

            response = AnalysisResponse(
                success=True,
                message="Sequence alignment completed successfully.",
                result=result,
                request_id=validated_request.request_id,
            )

            exit_code = 0

        if args.output_dir is not None:
            response_data = (
                response if isinstance(response, dict)
                else response_to_dict(response)
            )
            output_path = write_json_output(response_data, args.output_dir)
            response_data["output_file"] = str(output_path)
            print(json.dumps(response_data, indent=2))
        elif isinstance(response, dict):
            print(json.dumps(response, indent=2))
        else:
            print(response_to_json(response))

        logger.info(
            "Sequence analysis completed",
            extra={"request_id": args.request_id},
        )
        return exit_code

    except Exception as exc:
        response = handle_exception(exc, args.request_id)
        print(response_to_json(response))

        if response.message == "An internal error occurred.":
            return 1

        return 2


if __name__ == "__main__":
    raise SystemExit(main())

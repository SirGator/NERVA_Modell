use nerva_research::scenario::Scenario;
use nerva_research::{
    Result, error,
    runner::ResearchRunner,
    scenarios::{
        continual::ContinualScenario,
        gui_navigation::{GuiNavigation, PARAMETERS as NAVIGATION_PARAMETERS},
        hippocampal::{
            HippocampalScenario, PARAMETERS as HIPPOCAMPAL_PARAMETERS,
            association::AssociationScenario,
            causal::CausalScenario,
            chain::ChainScenario,
            contingency::{
                ContingencyScenario,
                capacity::{
                    CapacityScenario, replay_eligibility, replay_grown_dose, replay_grown_residual,
                    replay_homeostasis, replay_structural, replay_structural_consolidation,
                    replay_structural_decisions, replay_structural_exploration,
                },
                live_rate::{
                    LiveRateScenario,
                    growth::{
                        LiveGrowthScenario, lead::LeadGrowthScenario, replay_a_source,
                        replay_a_timing, replay_a_transfer, replay_b_source,
                    },
                    replay_b_factor,
                },
                replay_chemical, replay_electrical,
            },
            diagnosis::DiagnosisScenario,
            factorial::FactorialScenario,
            history::{HistoryScenario, PARAMETERS as HISTORY_PARAMETERS},
            mld02::Mld02Scenario,
            mld03::Mld03Scenario,
            multilevel::MultilevelScenario,
            precision::PrecisionScenario,
        },
        m0::{M0Scenario, parameter_names},
        m0_selection::{M0SelectionScenario, selection_parameter_names},
        paddle_ball::{
            FORECAST_PARAMETERS as PADDLE_FORECAST_PARAMETERS,
            INTERCEPT_PARAMETERS as PADDLE_INTERCEPT_PARAMETERS,
            MOTOR_PARAMETERS as PADDLE_MOTOR_PARAMETERS, PARAMETERS as PADDLE_BALL_PARAMETERS,
            PaddleBall, PaddleBallPlasticity, PaddleBallRegulation, PaddleForecast,
            PaddleIntercept, PaddleMotor, PaddleRally, PaddleTracking, RALLY_PARAMETERS,
            TRACKING_PARAMETERS as PADDLE_TRACKING_PARAMETERS,
        },
        recruited::{
            RecruitedScenario,
            development::StructuralRecruitment,
            regulation::RegulatedRecruitment,
            scaling::{
                ColdRecruitment, PARAMETERS as SCALING_PARAMETERS, RecruitedConflictingFeedback,
                RecruitedContextGrowth, RecruitedContextPrediction, RecruitedContextReplacement,
                RecruitedContextualRecombination, RecruitedContinualRecombination,
                RecruitedExclusiveRelay, RecruitedGeneralization, RecruitedLearnedRelay,
                RecruitedOverlappingRecombination, RecruitedPrediction,
                RecruitedPredictionAdaptation, RecruitedRecombination, RecruitedRelayCycle,
                RecruitedRelayExchange, RecruitedRelayFeedback, RecruitedSaturatedRecombination,
                RecruitedSharedSlotCycle, ScaledRecruitment,
            },
        },
        sensorimotor::{PARAMETERS as SENSORIMOTOR_PARAMETERS, SensorimotorScenario},
    },
    spec::ExperimentSpec,
};
use serde_json::json;
use std::{
    env, fs,
    io::{self, Read},
    path::PathBuf,
};

fn main() {
    if let Err(e) = execute() {
        eprintln!("nerva-research: {e}");
        std::process::exit(1);
    }
}
fn execute() -> Result<()> {
    let mut args = env::args().skip(1);
    let mode = args
        .next()
        .ok_or_else(|| error("mode required: plan/run/report/list"))?;
    if mode == "paddle-forecast-scale" {
        let tiles = args
            .next()
            .ok_or_else(|| error("tile count required"))?
            .parse::<usize>()
            .map_err(|e| error(e.to_string()))?;
        let seed = args
            .next()
            .ok_or_else(|| error("seed required"))?
            .parse::<u64>()
            .map_err(|e| error(e.to_string()))?;
        let repetitions = args
            .next()
            .map(|value| value.parse::<usize>())
            .transpose()
            .map_err(|e| error(e.to_string()))?
            .unwrap_or(24);
        if args.next().is_some() {
            return Err(error("unexpected paddle forecast scale argument"));
        }
        let result =
            nerva_research::scenarios::paddle_ball::run_forecast_tiles(tiles, seed, repetitions)?;
        println!("{result}");
        return Ok(());
    }
    if matches!(
        mode.as_str(),
        "contingency-electrical"
            | "contingency-chemical"
            | "contingency-eligibility"
            | "contingency-homeostasis"
            | "contingency-structural"
            | "contingency-structural-decisions"
            | "contingency-structural-exploration"
            | "contingency-structural-consolidation"
            | "contingency-grown-dose"
            | "contingency-grown-residual"
            | "contingency-b-factor"
            | "contingency-a-transfer"
            | "contingency-a-source"
            | "contingency-a-timing"
            | "contingency-b-source"
    ) {
        let path = args
            .next()
            .ok_or_else(|| error("archived contingency record required"))?;
        let auxiliary = if matches!(
            mode.as_str(),
            "contingency-chemical"
                | "contingency-homeostasis"
                | "contingency-structural"
                | "contingency-structural-decisions"
                | "contingency-structural-exploration"
                | "contingency-structural-consolidation"
                | "contingency-grown-dose"
                | "contingency-grown-residual"
                | "contingency-a-source"
                | "contingency-a-timing"
        ) {
            let path = args
                .next()
                .ok_or_else(|| error("archived replay control required"))?;
            let source = fs::read(path).map_err(|e| error(e.to_string()))?;
            Some(serde_json::from_slice(&source).map_err(|e| error(e.to_string()))?)
        } else {
            None
        };
        let old_dose = if mode == "contingency-grown-residual" {
            let path = args
                .next()
                .ok_or_else(|| error("archived grown-dose replay required"))?;
            let bytes = fs::read(path).map_err(|e| error(e.to_string()))?;
            Some(serde_json::from_slice(&bytes).map_err(|e| error(e.to_string()))?)
        } else {
            None
        };
        if args.next().is_some() {
            return Err(error("unexpected contingency replay argument"));
        }
        let source = fs::read(&path).map_err(|e| error(e.to_string()))?;
        let envelope = serde_json::from_slice(&source).map_err(|e| error(e.to_string()))?;
        let output = match auxiliary {
            Some(plan) if mode == "contingency-a-timing" => replay_a_timing(&envelope, &plan)?,
            Some(plan) if mode == "contingency-a-source" => replay_a_source(&envelope, &plan)?,
            Some(observations) if mode == "contingency-grown-residual" => {
                replay_grown_residual(&envelope, &observations, &old_dose.unwrap())?
            }
            Some(observations) if mode == "contingency-grown-dose" => {
                replay_grown_dose(&envelope, &observations)?
            }
            Some(observations) if mode == "contingency-structural-consolidation" => {
                replay_structural_consolidation(&envelope, &observations)?
            }
            Some(observations) if mode == "contingency-structural-exploration" => {
                replay_structural_exploration(&envelope, &observations)?
            }
            Some(observations) if mode == "contingency-structural-decisions" => {
                replay_structural_decisions(&envelope, &observations)?
            }
            Some(observations) if mode == "contingency-structural" => {
                replay_structural(&envelope, &observations)?
            }
            Some(observations) if mode == "contingency-homeostasis" => {
                replay_homeostasis(&envelope, &observations)?
            }
            Some(observations) => replay_chemical(&envelope, &observations)?,
            None if mode == "contingency-eligibility" => replay_eligibility(&envelope)?,
            None if mode == "contingency-b-factor" => replay_b_factor(&envelope)?,
            None if mode == "contingency-b-source" => replay_b_source(&envelope)?,
            None if mode == "contingency-a-transfer" => replay_a_transfer(&envelope)?,
            None => replay_electrical(&envelope)?,
        };
        println!(
            "{}",
            serde_json::to_string(&output).map_err(|e| error(e.to_string()))?
        );
        return Ok(());
    }
    if mode == "list" {
        if args.next().is_some() {
            return Err(error("list accepts no arguments"));
        }
        let mut catalog = json!({"scenarios":[{"name":"m0_sequence","parameters":parameter_names(),
                "metrics":M0Scenario.metric_names(),
                "interventions":M0Scenario.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"m0_selection","parameters":selection_parameter_names(),"metrics":M0SelectionScenario.metric_names(),
                "interventions":M0SelectionScenario.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"continual_sequences","parameters":["training_repetitions","symbol_interval_us","learning.a_plus","learning.a_minus"],
                "metrics":ContinualScenario.metric_names(),"interventions":ContinualScenario.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_baseline","parameters":[],"metrics":RecruitedScenario::Baseline.metric_names(),
                "interventions":RecruitedScenario::Baseline.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_protected","parameters":[],"metrics":RecruitedScenario::Protected.metric_names(),
                "interventions":RecruitedScenario::Protected.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_temporal","parameters":[],"metrics":RecruitedScenario::Temporal.metric_names(),
                "interventions":RecruitedScenario::Temporal.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_regulation","parameters":[],"metrics":RegulatedRecruitment.metric_names(),
                "interventions":RegulatedRecruitment.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_development","parameters":[],"metrics":StructuralRecruitment.metric_names(),
                "interventions":StructuralRecruitment.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_scaling","parameters":SCALING_PARAMETERS,"metrics":ScaledRecruitment.metric_names(),
                "interventions":ScaledRecruitment.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_cold","parameters":SCALING_PARAMETERS,"metrics":ColdRecruitment::Acquisition.metric_names(),
                "interventions":ColdRecruitment::Acquisition.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_retention","parameters":SCALING_PARAMETERS,"metrics":ColdRecruitment::Retention.metric_names(),
                "interventions":ColdRecruitment::Retention.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_late_learning","parameters":SCALING_PARAMETERS,"metrics":ColdRecruitment::LateLearning.metric_names(),
                "interventions":ColdRecruitment::LateLearning.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_prediction","parameters":SCALING_PARAMETERS,"metrics":RecruitedPrediction.metric_names(),
                "interventions":RecruitedPrediction.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_context_replacement","parameters":SCALING_PARAMETERS,"metrics":RecruitedContextReplacement.metric_names(),
                "interventions":RecruitedContextReplacement.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_context_growth","parameters":SCALING_PARAMETERS,"metrics":RecruitedContextGrowth.metric_names(),
                "interventions":RecruitedContextGrowth.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_context_prediction","parameters":SCALING_PARAMETERS,"metrics":RecruitedContextPrediction.metric_names(),
                "interventions":RecruitedContextPrediction.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_prediction_adaptation","parameters":SCALING_PARAMETERS,"metrics":RecruitedPredictionAdaptation.metric_names(),
                "interventions":RecruitedPredictionAdaptation.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_generalization","parameters":SCALING_PARAMETERS,"metrics":RecruitedGeneralization.metric_names(),
                "interventions":RecruitedGeneralization.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_exclusive_relay_recombination","parameters":SCALING_PARAMETERS,"metrics":RecruitedExclusiveRelay.metric_names(),
                "interventions":RecruitedExclusiveRelay.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_relay_feedback","parameters":SCALING_PARAMETERS,"metrics":RecruitedRelayFeedback::TimedGate.metric_names(),
                "interventions":RecruitedRelayFeedback::TimedGate.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_prefix_relay_feedback","parameters":SCALING_PARAMETERS,"metrics":RecruitedRelayFeedback::PrefixTrace.metric_names(),
                "interventions":RecruitedRelayFeedback::PrefixTrace.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_conflicting_feedback","parameters":SCALING_PARAMETERS,"metrics":RecruitedConflictingFeedback.metric_names(),
                "interventions":RecruitedConflictingFeedback.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_shared_slot_cycle","parameters":SCALING_PARAMETERS,"metrics":RecruitedSharedSlotCycle::Withdrawal.metric_names(),
                "interventions":RecruitedSharedSlotCycle::Withdrawal.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_ranked_slot_cycle","parameters":SCALING_PARAMETERS,"metrics":RecruitedSharedSlotCycle::Evidence.metric_names(),
                "interventions":RecruitedSharedSlotCycle::Evidence.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_relay_cycle","parameters":SCALING_PARAMETERS,"metrics":RecruitedRelayCycle.metric_names(),
                "interventions":RecruitedRelayCycle.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_relay_exchange","parameters":SCALING_PARAMETERS,"metrics":RecruitedRelayExchange.metric_names(),
                "interventions":RecruitedRelayExchange.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_learned_relay_recombination","parameters":SCALING_PARAMETERS,"metrics":RecruitedLearnedRelay.metric_names(),
                "interventions":RecruitedLearnedRelay.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_saturated_recombination","parameters":SCALING_PARAMETERS,"metrics":RecruitedSaturatedRecombination.metric_names(),
                "interventions":RecruitedSaturatedRecombination.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_continual_recombination","parameters":SCALING_PARAMETERS,"metrics":RecruitedContinualRecombination.metric_names(),
                "interventions":RecruitedContinualRecombination.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_contextual_recombination","parameters":SCALING_PARAMETERS,"metrics":RecruitedContextualRecombination.metric_names(),
                "interventions":RecruitedContextualRecombination.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_overlapping_recombination","parameters":SCALING_PARAMETERS,"metrics":RecruitedOverlappingRecombination.metric_names(),
                "interventions":RecruitedOverlappingRecombination.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"recruited_native_recombination","parameters":SCALING_PARAMETERS,"metrics":RecruitedRecombination.metric_names(),
                "interventions":RecruitedRecombination.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"gui_navigation","parameters":NAVIGATION_PARAMETERS,"metrics":GuiNavigation.metric_names(),
                "interventions":GuiNavigation.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"sensorimotor_size","parameters":SENSORIMOTOR_PARAMETERS,"metrics":SensorimotorScenario.metric_names(),
                "interventions":SensorimotorScenario.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"closed_loop_paddle_ball","parameters":PADDLE_BALL_PARAMETERS,"metrics":PaddleBall.metric_names(),
                "interventions":PaddleBall.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"hippocampal_causality","parameters":HIPPOCAMPAL_PARAMETERS,"metrics":CausalScenario.metric_names(),"interventions":CausalScenario.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"hippocampal_precision","parameters":HIPPOCAMPAL_PARAMETERS,"metrics":PrecisionScenario.metric_names(),"interventions":PrecisionScenario.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"hippocampal_direction_path","parameters":HIPPOCAMPAL_PARAMETERS,"metrics":DiagnosisScenario.metric_names(),"interventions":DiagnosisScenario.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"hippocampal_direction_strength","parameters":HIPPOCAMPAL_PARAMETERS,"metrics":FactorialScenario.metric_names(),"interventions":FactorialScenario.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"hippocampal_causal_chain","parameters":HIPPOCAMPAL_PARAMETERS,"metrics":ChainScenario.metric_names(),"interventions":ChainScenario.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"hippocampal_mld02","parameters":HIPPOCAMPAL_PARAMETERS,"metrics":Mld02Scenario.metric_names(),"interventions":Mld02Scenario.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"hippocampal_mld03","parameters":HIPPOCAMPAL_PARAMETERS,"metrics":Mld03Scenario.metric_names(),"interventions":Mld03Scenario.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"hippocampal_contingency","parameters":HIPPOCAMPAL_PARAMETERS,"metrics":ContingencyScenario.metric_names(),"interventions":ContingencyScenario.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"hippocampal_contingency_capacity","parameters":HIPPOCAMPAL_PARAMETERS,"metrics":CapacityScenario.metric_names(),"interventions":CapacityScenario.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"hippocampal_contingency_live_rate","parameters":nerva_research::scenarios::hippocampal::contingency::live_rate::PARAMETERS,"metrics":LiveRateScenario.metric_names(),"interventions":LiveRateScenario.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"hippocampal_contingency_live_growth","parameters":nerva_research::scenarios::hippocampal::contingency::live_rate::PARAMETERS,"metrics":LiveGrowthScenario.metric_names(),"interventions":LiveGrowthScenario.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"hippocampal_contingency_lead_growth","parameters":nerva_research::scenarios::hippocampal::contingency::live_rate::PARAMETERS,"metrics":LeadGrowthScenario::Lead.metric_names(),"interventions":LeadGrowthScenario::Lead.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"hippocampal_contingency_contrast_growth","parameters":nerva_research::scenarios::hippocampal::contingency::live_rate::PARAMETERS,"metrics":LeadGrowthScenario::Contrast.metric_names(),"interventions":LeadGrowthScenario::Contrast.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"hippocampal_contingency_deferred_growth","parameters":nerva_research::scenarios::hippocampal::contingency::live_rate::PARAMETERS,"metrics":LeadGrowthScenario::Deferred.metric_names(),"interventions":LeadGrowthScenario::Deferred.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"hippocampal_multilevel_diagnosis","parameters":HIPPOCAMPAL_PARAMETERS,"metrics":MultilevelScenario.metric_names(),"interventions":MultilevelScenario.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"hippocampal_learning_history","parameters":HISTORY_PARAMETERS,"metrics":HistoryScenario.metric_names(),"interventions":HistoryScenario.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"hippocampal_association","parameters":HIPPOCAMPAL_PARAMETERS,"metrics":AssociationScenario.metric_names(),"interventions":AssociationScenario.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()},
                {"name":"hippocampal_probe","parameters":HIPPOCAMPAL_PARAMETERS,"metrics":HippocampalScenario.metric_names(),
                "interventions":HippocampalScenario.interventions().iter().map(|i|i.name.clone()).collect::<Vec<_>>()}]});
        catalog["scenarios"].as_array_mut().expect("scenario catalog").push(json!({
            "name": PaddleBallPlasticity.name(), "parameters": PADDLE_BALL_PARAMETERS,
            "metrics": PaddleBallPlasticity.metric_names(),
            "interventions": PaddleBallPlasticity.interventions().into_iter().map(|i| i.name).collect::<Vec<_>>(),
        }));
        catalog["scenarios"].as_array_mut().expect("scenario catalog").push(json!({
            "name": PaddleBallRegulation.name(), "parameters": PADDLE_BALL_PARAMETERS,
            "metrics": PaddleBallRegulation.metric_names(),
            "interventions": PaddleBallRegulation.interventions().into_iter().map(|i| i.name).collect::<Vec<_>>(),
        }));
        catalog["scenarios"].as_array_mut().expect("scenario catalog").push(json!({
            "name": PaddleForecast.name(), "parameters": PADDLE_FORECAST_PARAMETERS,
            "metrics": PaddleForecast.metric_names(),
            "interventions": PaddleForecast.interventions().into_iter().map(|i| i.name).collect::<Vec<_>>(),
        }));
        catalog["scenarios"].as_array_mut().expect("scenario catalog").push(json!({
            "name": PaddleMotor.name(), "parameters": PADDLE_MOTOR_PARAMETERS,
            "metrics": PaddleMotor.metric_names(),
            "interventions": PaddleMotor.interventions().into_iter().map(|i| i.name).collect::<Vec<_>>(),
        }));
        catalog["scenarios"].as_array_mut().expect("scenario catalog").push(json!({
            "name": PaddleTracking.name(), "parameters": PADDLE_TRACKING_PARAMETERS,
            "metrics": PaddleTracking.metric_names(),
            "interventions": PaddleTracking.interventions().into_iter().map(|i| i.name).collect::<Vec<_>>(),
        }));
        catalog["scenarios"].as_array_mut().expect("scenario catalog").push(json!({
            "name": PaddleIntercept.name(), "parameters": PADDLE_INTERCEPT_PARAMETERS,
            "metrics": PaddleIntercept.metric_names(),
            "interventions": PaddleIntercept.interventions().into_iter().map(|i| i.name).collect::<Vec<_>>(),
        }));
        catalog["scenarios"].as_array_mut().expect("scenario catalog").push(json!({
            "name": PaddleRally.name(), "parameters": RALLY_PARAMETERS,
            "metrics": PaddleRally.metric_names(),
            "interventions": PaddleRally.interventions().into_iter().map(|i| i.name).collect::<Vec<_>>(),
        }));
        println!("{catalog}");
        return Ok(());
    }
    if !["plan", "run", "report"].contains(&mode.as_str()) {
        return Err(error("unknown mode"));
    }
    let mut spec_path = None;
    let mut output = None;
    while let Some(arg) = args.next() {
        match arg.as_str() {
            "--spec" if spec_path.is_none() => {
                spec_path = Some(PathBuf::from(
                    args.next()
                        .ok_or_else(|| error("--spec requires JSON path"))?,
                ))
            }
            "--output" if output.is_none() => {
                output = Some(PathBuf::from(
                    args.next().ok_or_else(|| error("--output requires path"))?,
                ))
            }
            _ => return Err(error(format!("unexpected argument: {arg}"))),
        }
    }
    let source = if let Some(path) = spec_path {
        fs::read_to_string(path).map_err(|e| error(e.to_string()))?
    } else {
        let mut text = String::new();
        io::stdin()
            .read_to_string(&mut text)
            .map_err(|e| error(e.to_string()))?;
        text
    };
    let spec =
        ExperimentSpec::parse(serde_json::from_str(&source).map_err(|e| error(e.to_string()))?)?;
    // Registration belongs at the application boundary, never in the generic runner.
    match spec.scenario.as_str() {
        "m0_sequence" => dispatch(M0Scenario, &mode, &spec, output),
        "m0_selection" => dispatch(M0SelectionScenario, &mode, &spec, output),
        "continual_sequences" => dispatch(ContinualScenario, &mode, &spec, output),
        "recruited_native_baseline" => dispatch(RecruitedScenario::Baseline, &mode, &spec, output),
        "recruited_native_protected" => {
            dispatch(RecruitedScenario::Protected, &mode, &spec, output)
        }
        "recruited_native_temporal" => dispatch(RecruitedScenario::Temporal, &mode, &spec, output),
        "recruited_native_regulation" => dispatch(RegulatedRecruitment, &mode, &spec, output),
        "recruited_native_development" => dispatch(StructuralRecruitment, &mode, &spec, output),
        "recruited_native_scaling" => dispatch(ScaledRecruitment, &mode, &spec, output),
        "recruited_native_cold" => dispatch(ColdRecruitment::Acquisition, &mode, &spec, output),
        "recruited_native_retention" => dispatch(ColdRecruitment::Retention, &mode, &spec, output),
        "recruited_native_late_learning" => {
            dispatch(ColdRecruitment::LateLearning, &mode, &spec, output)
        }
        "recruited_native_prediction" => dispatch(RecruitedPrediction, &mode, &spec, output),
        "recruited_native_context_replacement" => {
            dispatch(RecruitedContextReplacement, &mode, &spec, output)
        }
        "recruited_native_context_growth" => dispatch(RecruitedContextGrowth, &mode, &spec, output),
        "recruited_native_context_prediction" => {
            dispatch(RecruitedContextPrediction, &mode, &spec, output)
        }
        "recruited_native_prediction_adaptation" => {
            dispatch(RecruitedPredictionAdaptation, &mode, &spec, output)
        }
        "recruited_native_generalization" => {
            dispatch(RecruitedGeneralization, &mode, &spec, output)
        }
        "recruited_native_exclusive_relay_recombination" => {
            dispatch(RecruitedExclusiveRelay, &mode, &spec, output)
        }
        "recruited_native_relay_feedback" => {
            dispatch(RecruitedRelayFeedback::TimedGate, &mode, &spec, output)
        }
        "recruited_native_prefix_relay_feedback" => {
            dispatch(RecruitedRelayFeedback::PrefixTrace, &mode, &spec, output)
        }
        "recruited_native_conflicting_feedback" => {
            dispatch(RecruitedConflictingFeedback, &mode, &spec, output)
        }
        "recruited_native_shared_slot_cycle" => {
            dispatch(RecruitedSharedSlotCycle::Withdrawal, &mode, &spec, output)
        }
        "recruited_native_ranked_slot_cycle" => {
            dispatch(RecruitedSharedSlotCycle::Evidence, &mode, &spec, output)
        }
        "recruited_native_relay_cycle" => dispatch(RecruitedRelayCycle, &mode, &spec, output),
        "recruited_native_relay_exchange" => dispatch(RecruitedRelayExchange, &mode, &spec, output),
        "recruited_native_learned_relay_recombination" => {
            dispatch(RecruitedLearnedRelay, &mode, &spec, output)
        }
        "recruited_native_saturated_recombination" => {
            dispatch(RecruitedSaturatedRecombination, &mode, &spec, output)
        }
        "recruited_native_continual_recombination" => {
            dispatch(RecruitedContinualRecombination, &mode, &spec, output)
        }
        "recruited_native_contextual_recombination" => {
            dispatch(RecruitedContextualRecombination, &mode, &spec, output)
        }
        "recruited_native_overlapping_recombination" => {
            dispatch(RecruitedOverlappingRecombination, &mode, &spec, output)
        }
        "recruited_native_recombination" => dispatch(RecruitedRecombination, &mode, &spec, output),
        "paddle_ball_rally" => dispatch(PaddleRally, &mode, &spec, output),
        "paddle_ball_intercept" => dispatch(PaddleIntercept, &mode, &spec, output),
        "paddle_ball_tracking" => dispatch(PaddleTracking, &mode, &spec, output),
        "paddle_ball_motor" => dispatch(PaddleMotor, &mode, &spec, output),
        "paddle_ball_forecast" => dispatch(PaddleForecast, &mode, &spec, output),
        "paddle_ball_regulation" => dispatch(PaddleBallRegulation, &mode, &spec, output),
        "paddle_ball_plasticity" => dispatch(PaddleBallPlasticity, &mode, &spec, output),
        "closed_loop_paddle_ball" => dispatch(PaddleBall, &mode, &spec, output),
        "gui_navigation" => dispatch(GuiNavigation, &mode, &spec, output),
        "sensorimotor_size" => dispatch(SensorimotorScenario, &mode, &spec, output),
        "hippocampal_probe" => dispatch(HippocampalScenario, &mode, &spec, output),
        "hippocampal_causality" => dispatch(CausalScenario, &mode, &spec, output),
        "hippocampal_mld02" => dispatch(Mld02Scenario, &mode, &spec, output),
        "hippocampal_mld03" => dispatch(Mld03Scenario, &mode, &spec, output),
        "hippocampal_contingency" => dispatch(ContingencyScenario, &mode, &spec, output),
        "hippocampal_contingency_capacity" => dispatch(CapacityScenario, &mode, &spec, output),
        "hippocampal_contingency_live_rate" => dispatch(LiveRateScenario, &mode, &spec, output),
        "hippocampal_contingency_live_growth" => dispatch(LiveGrowthScenario, &mode, &spec, output),
        "hippocampal_contingency_lead_growth" => {
            dispatch(LeadGrowthScenario::Lead, &mode, &spec, output)
        }
        "hippocampal_contingency_contrast_growth" => {
            dispatch(LeadGrowthScenario::Contrast, &mode, &spec, output)
        }
        "hippocampal_contingency_deferred_growth" => {
            dispatch(LeadGrowthScenario::Deferred, &mode, &spec, output)
        }
        "hippocampal_multilevel_diagnosis" => dispatch(MultilevelScenario, &mode, &spec, output),
        "hippocampal_learning_history" => dispatch(HistoryScenario, &mode, &spec, output),
        "hippocampal_association" => dispatch(AssociationScenario, &mode, &spec, output),
        "hippocampal_causal_chain" => dispatch(ChainScenario, &mode, &spec, output),
        "hippocampal_precision" => dispatch(PrecisionScenario, &mode, &spec, output),
        "hippocampal_direction_path" => dispatch(DiagnosisScenario, &mode, &spec, output),
        "hippocampal_direction_strength" => dispatch(FactorialScenario, &mode, &spec, output),
        _ => Err(error(format!("unregistered scenario: {}", spec.scenario))),
    }
}
fn dispatch<S: Scenario>(
    scenario: S,
    mode: &str,
    spec: &ExperimentSpec,
    output: Option<PathBuf>,
) -> Result<()> {
    let runner = ResearchRunner { scenario };
    if mode == "plan" {
        let plan = runner.plan(spec)?;
        if let Some(output) = output {
            nerva_research::collector::ResultCollector::open(&output, &plan)?;
        }
        println!("{}", serde_json::to_string_pretty(&plan).unwrap());
    } else {
        let output = output.ok_or_else(|| error("--output required"))?;
        let report = runner.execute(spec, &output, mode == "report")?;
        println!(
            "SUMMARY {} trials in {}",
            report["counts"]["trials"],
            output.display()
        );
    }
    Ok(())
}

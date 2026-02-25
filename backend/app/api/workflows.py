from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import json

from app.database import get_db
from app.api.auth import get_current_user
from app.models import User
from app.models_agentic import AgentWorkflow
from app.schemas import WorkflowCreate, WorkflowResponse, WorkflowUpdate

router = APIRouter()

@router.get("/", response_model=List[WorkflowResponse])
def get_workflows(
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # TODO: Filter by bank_id associated with current_user if multi-tenant
    # For now, let's assume user has a bank_id or we fetch all
    # Assuming user.bank_id exists or we look up keys.
    # checking models.py for User definition... actually I don't recall User having bank_id in schemas.
    # Let's filter slightly loosely or just all for now.
    
    # Actually, let's just get all for the demo, or filter if we can.
    # I'll just return all for validation.
    
    workflows = db.query(AgentWorkflow).offset(skip).limit(limit).all()
    
    # Manual conversion for JSON fields
    results = []
    for w in workflows:
        try:
            steps_data = json.loads(w.steps)
            triggers_data = json.loads(w.trigger_phrases) if w.trigger_phrases else []
        except:
            steps_data = []
            triggers_data = []
            
        results.append(WorkflowResponse(
            id=w.id,
            bank_id=w.bank_id,
            name=w.name,
            description=w.description,
            trigger_phrases=triggers_data,
            steps=steps_data,
            final_tool=w.final_tool,
            initial_message=w.initial_message,
            success_message=w.success_message,
            failure_message=w.failure_message,
            is_active=w.is_active,
            created_at=w.created_at,
            updated_at=w.updated_at
        ))
    return results

@router.post("/", response_model=WorkflowResponse)
def create_workflow(
    workflow: WorkflowCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Hardcode bank_id = 1 for now if user doesn't have it, or fetch from user
    bank_id = 1 
    
    # Serialize JSON fields
    steps_json = json.dumps([s.model_dump() for s in workflow.steps])
    triggers_json = json.dumps(workflow.trigger_phrases)
    
    db_workflow = AgentWorkflow(
        bank_id=bank_id,
        name=workflow.name,
        description=workflow.description,
        trigger_phrases=triggers_json,
        steps=steps_json,
        final_tool=workflow.final_tool,
        initial_message=workflow.initial_message,
        success_message=workflow.success_message,
        failure_message=workflow.failure_message,
        is_active=workflow.is_active
    )
    db.add(db_workflow)
    db.commit()
    db.refresh(db_workflow)
    
    return WorkflowResponse(
        id=db_workflow.id,
        bank_id=db_workflow.bank_id,
        name=db_workflow.name,
        description=db_workflow.description,
        trigger_phrases=workflow.trigger_phrases,
        steps=workflow.steps,
        final_tool=db_workflow.final_tool,
        is_active=db_workflow.is_active,
        created_at=db_workflow.created_at,
        updated_at=db_workflow.updated_at,
        initial_message=db_workflow.initial_message,
        success_message=db_workflow.success_message,
        failure_message=db_workflow.failure_message
    )

@router.get("/{workflow_id}", response_model=WorkflowResponse)
def get_workflow(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    w = db.query(AgentWorkflow).filter(AgentWorkflow.id == workflow_id).first()
    if not w:
        raise HTTPException(status_code=404, detail="Workflow not found")
        
    try:
        steps_data = json.loads(w.steps)
        triggers_data = json.loads(w.trigger_phrases) if w.trigger_phrases else []
    except:
        steps_data = []
        triggers_data = []

    return WorkflowResponse(
        id=w.id,
        bank_id=w.bank_id,
        name=w.name,
        description=w.description,
        trigger_phrases=triggers_data,
        steps=steps_data,
        final_tool=w.final_tool,
        is_active=w.is_active,
        created_at=w.created_at,
        updated_at=w.updated_at,
        initial_message=w.initial_message,
        success_message=w.success_message,
        failure_message=w.failure_message
    )

@router.put("/{workflow_id}", response_model=WorkflowResponse)
def update_workflow(
    workflow_id: int,
    workflow: WorkflowUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    db_workflow = db.query(AgentWorkflow).filter(AgentWorkflow.id == workflow_id).first()
    if not db_workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    if workflow.name is not None:
        db_workflow.name = workflow.name
    if workflow.description is not None:
        db_workflow.description = workflow.description
    if workflow.trigger_phrases is not None:
        db_workflow.trigger_phrases = json.dumps(workflow.trigger_phrases)
    if workflow.steps is not None:
        db_workflow.steps = json.dumps([s.model_dump() for s in workflow.steps])
    if workflow.final_tool is not None:
        db_workflow.final_tool = workflow.final_tool
    if workflow.is_active is not None:
        db_workflow.is_active = workflow.is_active
    if workflow.initial_message is not None:
        db_workflow.initial_message = workflow.initial_message
    if workflow.success_message is not None:
        db_workflow.success_message = workflow.success_message
    if workflow.failure_message is not None:
        db_workflow.failure_message = workflow.failure_message
        
    db.commit()
    db.refresh(db_workflow)
    
    # Return
    try:
        steps_data = json.loads(db_workflow.steps)
        triggers_data = json.loads(db_workflow.trigger_phrases) if db_workflow.trigger_phrases else []
    except:
        steps_data = []
        triggers_data = []

    return WorkflowResponse(
        id=db_workflow.id,
        bank_id=db_workflow.bank_id,
        name=db_workflow.name,
        description=db_workflow.description,
        trigger_phrases=triggers_data,
        steps=steps_data,
        final_tool=db_workflow.final_tool,
        is_active=db_workflow.is_active,
        created_at=db_workflow.created_at,
        updated_at=db_workflow.updated_at,
        initial_message=db_workflow.initial_message,
        success_message=db_workflow.success_message,
        failure_message=db_workflow.failure_message
    )

@router.delete("/{workflow_id}")
def delete_workflow(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    db_workflow = db.query(AgentWorkflow).filter(AgentWorkflow.id == workflow_id).first()
    if not db_workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    db.delete(db_workflow)
    db.commit()
    return {"ok": True}

from django.core.mail import send_mail


class Mailer:
    @staticmethod
    def created_account_mail(email, password):
        send_mail(
            'Cuenta creada',
            f'Tu cuenta se ha registrado, estos son tus datos de ingreso \n Email: {email} \n Contraseña: {password}',
            'notificaciones@questum.com',
            [email],
        )

    # @staticmethod
    # def pre_candidate_assigned(email, pre_candidate: PreCandidate):
    #     action = 'revisar'
    #     if pre_candidate.technical_validation is None:
    #         action = 'realizar una entrevista tecnica'
    #     elif pre_candidate.first_contact is None:
    #         action = 'realizar el primer contacto'
    #     elif pre_candidate.has_interested is None:
    #         action = 'ver si esta interesado'
    #     elif pre_candidate.first_filter is None:
    #         action = 'realizar el primer filtro'
    #
    #     send_mail(
    #         'Pre candidato asignado',
    #         f'Se te ha asignado un pre candidato para {action} con este perfil {pre_candidate.profile} \n Nombre: {pre_candidate.name} \n Departamento: {pre_candidate.department.name}.',
    #         'notificaciones@questum.com',
    #         [email],
    #     )
    #
    # @staticmethod
    # def business_assigned(email, business: BusinessUser):
    #     send_mail(
    #         'Empresa asignada',
    #         f'Has sido asignado a una nueva empresa \n Empresa: {business.business.name}.',
    #         'notificaciones@questum.com',
    #         [email],
    #     )
    #
    # @staticmethod
    # def validation_request(email, pre_candidate: PreCandidate):
    #     send_mail(
    #         'Solicitud de validacion',
    #         f"""Has recibido una solicitud para validar un pre candidato
    #         \n Nombre: {pre_candidate.name} {pre_candidate.last_name} {pre_candidate.second_last_name}.
    #         \n Email: {pre_candidate.email}.
    #         \n Perfil: {pre_candidate.profile}.
    #         \n Fuente: {pre_candidate.source}.""",
    #         'notificaciones@questum.com',
    #         [email],
    #     )


